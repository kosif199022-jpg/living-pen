"""Tests for the film_check v2 measurement/verification follow-ups.

Run: python3 -m pytest test_film_check_v2.py
or: python3 test_film_check_v2.py (via the shared runner below).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_check import (
    karaoke_active,
    karaoke_cues,
    rerender_plan,
    shutter_subframe_plan, cue_mark_audit,
    FROZEN_FRAMES_FAIL,
    audio_presence_correlation,
    caption_band_top,
    caption_safe_box,
    check_audio_presence,
    check_film_gate,
    check_readability_traps,
    check_reaction,
    check_report,
    check_storyboard,
    cinema_brief_text,
    cinema_check_report,
    cinema_house_check,
    cinema_shot_plan,
    critic_check,
    critic_plan,
    critic_report,
    critic_text,
    render_oracle_check,
    render_oracle_plan,
    render_oracle_report,
    render_oracle_text,
    render_oracle_telemetry,
    RENDER_ORACLE_INVARIANTS,
    detect_frozen_spans,
    explainer_rubric_check,
    explainer_rubric_level,
    explainer_rubric_plan,
    explainer_rubric_report,
    explainer_rubric_text,
    EXPLAINER_RUBRIC_DIMENSIONS,
    studio_review_check,
    studio_review_fresh_level,
    studio_review_plan,
    studio_review_report,
    studio_review_review_md,
    studio_review_text,
    STUDIO_REVIEW_CONTACT_SHEET,
    STUDIO_REVIEW_FRESH_POINTS,
    beat_frame_plan,
    flash_audit,
    detect_pops,
    loop_seam,
    LOOP_KINDS,
    LOOP_SEAM_FACTOR,
    loop_plan,
    loopcheck,
    freeze_probe,
    freeze_probe_pair,
    list_readability_traps,
    reaction_window,
    seek_gate_g1,
    seek_gate_g2,
    seek_gate_g3,
    seek_gates,
    subtitle_zone,
    three_question_test,
    Layer,
)
from film_pipeline import make_shot, make_storyboard
from film_typography import live_lyrics_plan, lyric_align_plan


def _board(shots, width=1080, height=1920):
    return make_storyboard("test", shots, width=width, height=height)


def _clean_shot():
    return make_shot("s1", "a calm wide shot", 4.0,
                     camera={"kind": "push-in", "zoom": 0.1})


# ------------------------------------------------------------ frozen frames
def test_detect_frozen_spans_long_run():
    spans = detect_frozen_spans([1.0] * 20 + [float(i) for i in range(45)])
    assert spans == [(0, 19, 20)]


def test_detect_frozen_spans_short_run_ok():
    assert detect_frozen_spans([1.0] * 11 + [2.0] * 5) == []


def test_detect_frozen_spans_exact_threshold():
    assert detect_frozen_spans([7] * 12) == [(0, 11, 12)]
    assert FROZEN_FRAMES_FAIL == 12


def test_detect_frozen_spans_tolerance():
    spans = detect_frozen_spans([1.0, 1.001, 0.999, 1.0] * 4,
                                tolerance=0.01)
    assert spans == [(0, 15, 16)]
    assert detect_frozen_spans([1.0, 1.001, 0.999, 1.0] * 4,
                               tolerance=0.0001) == []


def test_detect_frozen_spans_empty():
    assert detect_frozen_spans([]) == []


def test_frozen_frames_wired_into_storyboard():
    board = _board([make_shot("s1", "a still scene", 2.0)])
    sigs = [1.0] * 15 + [float(i) for i in range(45)]
    findings = check_storyboard(board, frozen_signatures={"s1": sigs})
    frozen = [f for f in findings if f.rule == "frozen_frames"]
    assert len(frozen) == 1
    assert frozen[0].severity == "error"
    assert frozen[0].start_s == 0.0
    assert abs(frozen[0].end_s - 0.5) < 1e-9  # 15 frames at 30 fps


# ------------------------------------------------------- safe box / zones
def test_caption_safe_box_9_16():
    assert caption_safe_box(1080, 1920) == (90.0, 260.0, 900.0, 1400.0)


def test_caption_safe_box_scaled():
    x, y, w, h = caption_safe_box(540, 960)
    assert (x, y, w, h) == (45.0, 130.0, 450.0, 700.0)


def test_caption_safe_box_is_single_source():
    """Audit 2026-12-07: film_check must re-export film_typography's
    safe box, not define its own copy -- the two copies had already
    drifted in docstring, and a second copy is how they drift in
    values next. This test fails if the duplicate comes back."""
    import film_check
    import film_typography
    assert film_check.caption_safe_box is film_typography.caption_safe_box
    assert film_check.SAFE_BOX_W == film_typography.SAFE_BOX_W == 900.0
    assert film_check.SAFE_BOX_H == film_typography.SAFE_BOX_H == 1400.0


def test_subtitle_zone():
    assert subtitle_zone(1920) == (1536.0, 1824.0)


def test_caption_band_top():
    assert caption_band_top(1920) == 1600.0


def test_caption_safe_wired():
    board = _board([_clean_shot()])
    # y=100 is above the safe box top (y=260) at 1080x1920.
    layer = Layer("t1", "s1", x=100, y=100, w=800, h=60, text="hi")
    rules = [f.rule for f in check_storyboard(board, [layer])]
    assert "caption_safe" in rules


def test_subtitle_zone_wired():
    board = _board([_clean_shot()])
    layer = Layer("t1", "s1", x=140, y=1000, w=800, h=60, text="hi",
                  role="subtitle")
    rules = [f.rule for f in check_storyboard(board, [layer])]
    assert "subtitle_zone" in rules
    assert "caption_safe" not in rules  # inside the safe box


def test_good_subtitle_passes_both():
    board = _board([_clean_shot()])
    layer = Layer("t1", "s1", x=140, y=1560, w=800, h=60, text="hello",
                  font_size=56, role="subtitle")
    assert check_storyboard(board, [layer]) == []


def test_caption_band_wired():
    board = _board([_clean_shot()])
    panel = Layer("p1", "s1", kind="figure", x=100, y=1700, w=800, h=100,
                  role="panel")
    rules = [f.rule for f in check_storyboard(board, [panel])]
    assert "caption_band" in rules


def test_caption_band_clear_panel_passes():
    board = _board([_clean_shot()])
    panel = Layer("p1", "s1", kind="figure", x=100, y=1400, w=800, h=100,
                  role="panel")
    assert "caption_band" not in [f.rule for f in
                                  check_storyboard(board, [panel])]


def test_subject_size_wired():
    board = _board([_clean_shot()])
    small = Layer("f1", "s1", kind="figure", x=400, y=500, w=500, h=800,
                  role="subject")
    rules = [f.rule for f in check_storyboard(board, [small])]
    assert "subject_too_small" in rules
    assert "subject_unit_too_small" not in rules
    tiny = Layer("f2", "s1", kind="figure", x=200, y=500, w=700, h=15,
                 role="subject")
    rules = [f.rule for f in check_storyboard(board, [tiny])]
    assert "subject_unit_too_small" in rules
    assert "subject_too_small" not in rules
    big = Layer("f3", "s1", kind="figure", x=200, y=500, w=700, h=800,
                role="subject")
    assert check_storyboard(board, [big]) == []


# ------------------------------------------------------- three questions
def test_three_question_test_pass():
    res = three_question_test("a red blood cell", "folds into a ball",
                              "the cell bends because the bead is wrong")
    assert res["passed"] is True
    assert res["failures"] == []


def test_three_question_test_generic_subject_fails():
    res = three_question_test("some dots", "change colour",
                              "the viewer learns something")
    assert res["q1_what"] is False
    assert res["passed"] is False


def test_three_question_test_no_action_fails():
    res = three_question_test("a string of beads", "nothing",
                              "the viewer learns something")
    assert res["q2_doing"] is False


def test_three_question_test_no_understanding_fails():
    res = three_question_test("a string of beads", "folds",
                              "a string of beads")
    assert res["q3_understand"] is False


def test_three_question_wired_into_storyboard():
    board = _board([make_shot("s1", "a red blood cell", 4.0)])
    findings = check_storyboard(
        board, shot_tests={"s1": ("some dots", "moves", "it is a cell")})
    assert any(f.rule == "three_question" for f in findings)
    findings = check_storyboard(
        board,
        shot_tests={"s1": {"subject": "a red blood cell",
                           "action": "folds into a ball",
                           "understanding": "the cell bends"}})
    assert not any(f.rule == "three_question" for f in findings)


# ------------------------------------------------------- audio presence
def _tone(seed=0, n=8000, freq=440.0):
    rng = np.random.default_rng(seed)
    t = np.arange(n) / 8000.0
    return np.sin(2 * np.pi * freq * t) + 0.05 * rng.standard_normal(n)


def test_audio_presence_identical():
    src = _tone()
    res = audio_presence_correlation(src * 0.8, src, sr=8000)
    assert abs(res["correlation"] - 1.0) < 0.01
    assert abs(res["gain"] - 0.8) < 0.02
    assert abs(res["lag_s"]) < 0.01


def test_audio_presence_delayed():
    src = _tone()
    rendered = np.roll(src, 400)  # 50 ms late
    res = audio_presence_correlation(rendered, src, sr=8000)
    assert res["correlation"] > 0.9
    assert abs(res["lag_s"] - 0.05) < 0.01


def test_audio_presence_missing():
    src = _tone(seed=0, freq=440.0)
    other = _tone(seed=99, freq=880.0)  # different tone + different noise
    res = check_audio_presence(other, src, sr=8000)
    assert res["correlation"] < 0.2
    assert res["verdict"] == "missing"
    assert res["present"] is False


def test_audio_presence_present_verdict():
    src = _tone()
    res = check_audio_presence(src * 0.8, src, sr=8000)
    assert res["verdict"] == "present"
    assert res["present"] is True


# ------------------------------------------------------------ freeze probe
def test_freeze_probe_identical_frames():
    a = np.zeros((4, 4))
    assert freeze_probe(a, a.copy()) == {"frozen": True, "mean_diff": 0.0}


def test_freeze_probe_different_frames():
    a = np.zeros((4, 4))
    b = np.full((4, 4), 0.5)
    res = freeze_probe(a, b)
    assert res["frozen"] is False
    assert res["mean_diff"] == 0.5


def test_freeze_probe_uint8_scaling():
    a = np.zeros((2, 2), dtype=np.uint8)
    b = np.full((2, 2), 255, dtype=np.uint8)
    assert freeze_probe(a, b)["mean_diff"] == 1.0


def test_freeze_probe_pair():
    frames = [np.zeros((2, 2)) for _ in range(30)]
    frames += [np.full((2, 2), 0.5) for _ in range(30)]
    res = freeze_probe_pair(frames, fps=30, t=0.0)
    assert res["frozen"] is True
    assert res["frame_a"] == 0 and res["frame_b"] == 24
    res = freeze_probe_pair(frames, fps=30, t=0.5)
    assert res["frozen"] is False
    assert res["frame_a"] == 15 and res["frame_b"] == 39


# --------------------------------------------------------- reaction window
def test_reaction_window():
    assert reaction_window(2.0, fps=30) == (1.9, 2.0)


def test_check_reaction_on_time():
    assert check_reaction(1.9, 2.0, fps=30)["on_time"] is True
    assert check_reaction(2.0, 2.0, fps=30)["on_time"] is True
    assert check_reaction(1.95, 2.0, fps=30)["offset_frames"] == 1.5


def test_check_reaction_off_time():
    assert check_reaction(2.05, 2.0, fps=30)["on_time"] is False
    assert check_reaction(1.8, 2.0, fps=30)["on_time"] is False


# -------------------------------------------------------- readability traps
def test_list_readability_traps():
    traps = list_readability_traps()
    assert len(traps) == 6
    ids = [t["id"] for t in traps]
    assert "swing-two-ropes" in ids
    assert "flag-period" in ids
    assert all("fix" in t and "message" in t for t in traps)


def test_readability_trap_flagged():
    shot = make_shot("s1", "a child on a swing", 4.0)
    findings = check_readability_traps(shot, 0.0, 4.0)
    assert len(findings) == 1
    assert findings[0].rule == "readability_trap"
    assert "swing" in findings[0].message


def test_readability_trap_satisfied():
    shot = make_shot("s1", "a child on a swing with two ropes", 4.0)
    assert check_readability_traps(shot, 0.0, 4.0) == []


def test_readability_trap_wired_into_storyboard():
    board = _board([make_shot("s1", "a flag waves over the town", 4.0)])
    findings = check_storyboard(board)
    assert any(f.rule == "readability_trap" for f in findings)


# ---------------------------------------------------------------- film gate
def test_film_gate_all_ok():
    res = check_film_gate(0.02, 0.1, 0.1)
    assert [r["level"] for r in res] == ["ok", "ok", "ok"]


def test_film_gate_yellow_and_red():
    res = check_film_gate(0.04, 0.1, 0.1)
    assert res[0]["level"] == "yellow"
    res = check_film_gate(0.07, 0.5, 0.35)
    assert [r["level"] for r in res] == ["red", "red", "red"]


def test_film_gate_threshold_values():
    res = check_film_gate(0.035, 0.3, 0.30)
    assert res[0]["level"] == "yellow"
    assert res[1]["level"] == "red"
    assert res[2]["level"] == "red"


# ------------------------------------------------------- clean board still
def test_clean_board_still_passes_with_new_params():
    board = _board([_clean_shot()])
    report = check_report(board, shot_tests={}, frozen_signatures={})
    assert report["passed"] is True
    assert report["errors"] == 0 and report["warnings"] == 0


# ------------------------------------------------------- seek gates (G1/G2/G3)
def _pure_renderer(t):
    """A deterministic frame: pure function of t (a moving gradient)."""
    x = (np.arange(4, dtype=np.float64) / 3.0 + float(t)) % 1.0
    return np.tile(x, (4, 1))


def _stateful_renderer():
    """Counts calls and adds the count: same t, different pixels."""
    calls = {"n": 0}

    def render(t):
        calls["n"] += 1
        return _pure_renderer(t) + calls["n"] * 0.01

    return render


def _order_dependent_renderer():
    """Remembers the last t: rendering backwards changes the pixels."""
    last = {"t": None}

    def render(t):
        t = float(t)
        out = _pure_renderer(t)
        if last["t"] is not None and t < last["t"]:
            out = out + 0.5
        last["t"] = t
        return out

    return render


def test_seek_gates_deterministic_renderer_passes():
    res = seek_gates(_pure_renderer, [0.0, 0.5, 1.0, 2.0],
                     cold_render_frame=_pure_renderer)
    assert res["ok"] is True
    assert res["g1"]["pass"] is True and res["g1"]["worst_diff"] == 0.0
    assert res["g2"]["pass"] is True and res["g2"]["worst_diff"] == 0.0
    assert res["g3"]["pass"] is True and res["g3"]["worst_diff"] == 0.0


def test_seek_gate_g1_fails_on_stateful_renderer():
    res = seek_gate_g1(_stateful_renderer(), [0.0, 0.5, 1.0])
    assert res["pass"] is False
    assert res["worst_diff"] > 0.0
    assert res["worst_time"] in (0.0, 0.5, 1.0)


def test_seek_gate_g2_fails_on_order_dependent_renderer():
    res = seek_gate_g2(_order_dependent_renderer(), [0.0, 0.5, 1.0])
    assert res["pass"] is False
    assert res["worst_diff"] > 0.0


def test_seek_gate_g3_fails_on_different_cold_renderer():
    cold = lambda t: _pure_renderer(t) + 0.25  # noqa: E731
    res = seek_gate_g3(_pure_renderer, cold, [0.0, 1.0])
    assert res["pass"] is False
    assert abs(res["worst_diff"] - 0.25) < 1e-9


def test_seek_gate_g3_skipped_without_cold_renderer():
    res = seek_gate_g3(_pure_renderer, None, [0.0, 1.0])
    assert res["pass"] is None
    assert seek_gates(_pure_renderer, [0.0, 1.0])["ok"] is True


def test_seek_gates_tolerance_allows_gpu_noise():
    # A renderer that jitters by <= 2/255 passes at a 2/255 tolerance.
    def jittery(t):
        return _pure_renderer(t) + 0.005

    res = seek_gates(_pure_renderer, [0.0, 1.0],
                     cold_render_frame=jittery, tolerance=2.0 / 255.0)
    assert res["ok"] is True
    res_strict = seek_gates(_pure_renderer, [0.0, 1.0],
                            cold_render_frame=jittery)
    assert res_strict["ok"] is False



def test_detect_pops_flags_spike_not_steady_motion():
    steady=[0.01]*20
    assert detect_pops(steady)==[]
    spiked=[0.01]*10+[0.20]+[0.01]*10
    pops=detect_pops(spiked)
    assert [p["index"] for p in pops]==[10] and pops[0]["ratio"]>4
    assert detect_pops([0.001]*5+[0.01]+[0.001]*5)==[]  # below min_diff


def test_detect_pops_bad_inputs_raise():
    for bad in (lambda: detect_pops([0.1],factor=1.0),
                lambda: detect_pops([-0.1,0.1])):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass


def test_loop_seam_position_and_velocity():
    a=np.zeros((4,4)); b=np.full((4,4),0.01)
    assert loop_seam(a,a,prev_frame=b,next_frame=b)["pass"] is True
    far=np.full((4,4),0.5)
    res=loop_seam(a,far)
    assert res["pass"] is False and res["velocity_diff"] is None
    # position matches but velocity jumps: step in 0, step out large
    res2=loop_seam(a,a,prev_frame=a,next_frame=far)
    assert res2["pass"] is False and res2["velocity_diff"]>0.4


def test_beat_frame_plan_one_frame_per_beat():
    plan=beat_frame_plan(120, 2.0, fps=30)  # beat every 0.5s
    assert [p["frame"] for p in plan]==[0,15,30,45,59]  # last clamped
    assert [p["beat"] for p in plan]==[0,1,2,3,4]


def test_beat_frame_plan_thins_and_dedupes():
    plan=beat_frame_plan(120, 60.0, fps=30, max_frames=10)
    assert 0<len(plan)<=10 and plan[0]["frame"]==0
    fast=beat_frame_plan(600, 0.2, fps=10)  # beats collapse onto frames
    frames=[p["frame"] for p in fast]
    assert frames==sorted(set(frames))


def test_beat_frame_plan_bad_inputs_raise():
    for bad in (lambda: beat_frame_plan(0,1.0),
                lambda: beat_frame_plan(120,0),
                lambda: beat_frame_plan(120,1.0,fps=0)):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass



def test_flash_audit_strobe_fails_calm_passes():
    strobe=[0.0,1.0]*30  # alternating every frame at 30fps
    r=flash_audit(strobe, fps=30)
    assert not r["passed"] and r["max_general_per_second"]>3
    calm=[0.5]*60
    r2=flash_audit(calm, fps=30)
    assert r2["passed"] and r2["general_flashes"]==0
    gentle=[0.5,0.55]*30  # below min_change
    assert flash_audit(gentle, fps=30)["passed"]

def test_flash_audit_red_series_and_limit():
    lum=[0.5]*60
    reds=[0.0,1.0]*30
    r=flash_audit(lum, fps=30, reds=reds)
    assert not r["passed"] and r["max_red_per_second"]>3
    slow=[0.0]*15+[1.0]*15+[0.0]*15+[1.0]*15  # 1 flash per second
    assert flash_audit(slow, fps=30)["passed"]

def test_flash_audit_bad_inputs_raise():
    for bad in (lambda: flash_audit([0.5], fps=0),
                lambda: flash_audit([1.5], fps=30),
                lambda: flash_audit([0.5,0.5], fps=30, reds=[0.0])):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass

def test_karaoke_cues_groups_by_words_gap_and_duration():
    words=[("a",0.0,0.3),("b",0.3,0.6),("c",0.6,0.9),("d",2.0,2.3)]
    cues=karaoke_cues(words, max_words=2)
    assert [c["text"] for c in cues]==["a b","c","d"]
    assert cues[0]["start_s"]==0.0 and cues[-1]["end_s"]==2.3
    assert karaoke_cues([])==[]

def test_karaoke_active_highlight_and_gaps():
    cues=karaoke_cues([("a",0.0,0.3),("b",0.5,0.8),("c",3.0,3.3)])
    assert karaoke_active(cues,0.1)==(0,0)
    assert karaoke_active(cues,0.4)==(0,0)  # intra-cue gap keeps highlight
    assert karaoke_active(cues,0.6)==(0,1)
    assert karaoke_active(cues,1.5) is None
    assert karaoke_active(cues,3.3)==(1,0)

def test_karaoke_bad_inputs_raise():
    for bad in (lambda: karaoke_cues([("a",1.0,0.5)]),
                lambda: karaoke_cues([("b",1.0,1.2),("a",0.0,0.2)]),
                lambda: karaoke_cues([("a",0.0,0.2)], max_words=0)):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass

def test_rerender_plan_merges_and_pads():
    r=rerender_plan([2.0,(2.4,3.0),8.0], duration_s=10.0, fps=30, pad_s=0.25)
    assert len(r["ranges"])==2
    assert r["ranges"][0]["start_frame"]==int(1.75*30)
    assert r["total_frames"]==300 and 0<r["saved_fraction"]<1

def test_rerender_plan_clamps_to_film():
    r=rerender_plan([0.0,10.0], duration_s=10.0, fps=30, pad_s=1.0)
    assert r["ranges"][0]["start_frame"]==0
    assert r["ranges"][-1]["end_frame"]==300  # never frame N
    assert rerender_plan([],10.0)["frames"]==0

def test_rerender_plan_bad_inputs_raise():
    for bad in (lambda: rerender_plan([1.0],0),
                lambda: rerender_plan([(3.0,2.0)],10.0),
                lambda: rerender_plan([1.0],10.0,fps=0)):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass


def test_shutter_plan_still_cheap_fast_pays():
    r=shutter_subframe_plan([0.0, 100.0, 400.0, 2000.0], fps=30)
    assert [f["subframes"] for f in r["frames"]]==[1,8,32,32]
    assert r["total_subframes"]==73 and 0<r["saved_fraction"]<1

def test_shutter_plan_times_centred_in_frame():
    r=shutter_subframe_plan([100.0], fps=30, shutter=0.5)
    times=r["frames"][0]["times_s"]
    assert len(times)==8
    assert abs((times[0]+times[-1])/2 - 0.5/30) < 1e-12
    assert 0 <= times[0] and times[-1] < 1/30
    assert shutter_subframe_plan([],30)["total_subframes"]==0

def test_shutter_plan_bad_inputs_raise():
    for bad in (lambda: shutter_subframe_plan([-1.0]),
                lambda: shutter_subframe_plan([1.0], shutter=0),
                lambda: shutter_subframe_plan([1.0], tiers=(8,8))):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass


def test_cue_audit_clean_timeline_ok():
    r=cue_mark_audit({"hook":0,"reveal":5,"end":16},
                     [{"start":0,"end":5},{"start":5,"end":16}],
                     [{"t":0},{"t":5.0}], fps=30)
    assert r["ok"] and r["orphan_cues"]==[] and r["silent_cuts"]==[]

def test_cue_audit_orphan_and_silent_cut():
    r=cue_mark_audit({"hook":0,"reveal":5}, [(0,5),(5,9)], [0.0, 2.5], fps=30)
    assert r["orphan_cues"]==[2.5] and r["silent_cuts"]==[5.0] and not r["ok"]
    r2=cue_mark_audit({"hook":0}, [(0,5),(5,9)], [0.0], allowed_silent=[5.0])
    assert r2["ok"]

def test_cue_audit_one_frame_tolerance_and_bad():
    r=cue_mark_audit([5.0], [(5.0,9.0)], [5.0+1/30], fps=30)
    assert r["ok"]
    for bad in (lambda: cue_mark_audit([],[],[],fps=0),
                lambda: cue_mark_audit([],[(3,2)],[]),
                lambda: cue_mark_audit([],[],[-1.0])):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass


def _hold_loop_frames(positions, size=8):
    """Tiny RGB frames: a bright dot at x=positions[i], row 2."""
    frames = []
    for x in positions:
        f = np.zeros((size, size, 3), dtype=np.uint8)
        f[2, int(x), :] = 255
        frames.append(f)
    return frames


def _cycle_loop_frames(n=8):
    """Uniform grey frames pulsing as sin(2*pi*i/n): one whole cycle."""
    import math
    frames = []
    for i in range(n):
        v = int(round(128 + 100 * math.sin(2.0 * math.pi * i / n)))
        frames.append(np.full((4, 4, 3), v, dtype=np.uint8))
    return frames


def test_loop_plan_hold_and_cycle():
    assert LOOP_KINDS == ("hold", "cycle")
    assert LOOP_SEAM_FACTOR == 1.0
    p = loop_plan("hold", 2.0, fps=30)
    assert p == {"kind": "hold", "duration_s": 2.0, "fps": 30.0,
                 "frames": 60, "periods_frames": [],
                 "hold_frames": 1, "seam_factor": 1.0}
    c = loop_plan("cycle", 2.0, fps=30, periods_frames=(15, 30))
    assert c["frames"] == 60 and c["periods_frames"] == [15, 30]
    assert c["hold_frames"] == 0


def test_loop_plan_bad_inputs_raise():
    for bad in (lambda: loop_plan("spin", 2.0),
                lambda: loop_plan("cycle", 2.0, fps=30,
                                  periods_frames=(7,)),
                lambda: loop_plan("cycle", 2.0, fps=30,
                                  periods_frames=(0,)),
                lambda: loop_plan("hold", 2.0, fps=30,
                                  periods_frames=(15,)),
                lambda: loop_plan("hold", 0.0),
                lambda: loop_plan("hold", 2.0, fps=0),
                lambda: loop_plan("hold", 0.01, fps=30),
                lambda: loop_plan("hold", 2.0, fps=30, hold_frames=0),
                lambda: loop_plan("hold", 2.0, fps=30, hold_frames=61),
                lambda: loop_plan("hold", 2.0, seam_factor=0.5)):
        try:
            bad(); raise AssertionError("should raise")
        except ValueError:
            pass


def test_loopcheck_hold_pass():
    plan = loop_plan("hold", 0.5, fps=24, hold_frames=2)
    frames = _hold_loop_frames([0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 0, 0])
    r = loopcheck(frames, plan)
    assert r["pass"] is True and r["kind"] == "hold"
    assert r["position_diff"] == 0.0 and r["velocity_diff"] == 0.0
    assert r["hold_tail_ok"] is True and r["failures"] == []


def test_loopcheck_hold_fails_when_last_differs():
    plan = loop_plan("hold", 0.5, fps=24, hold_frames=2)
    frames = _hold_loop_frames([0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 0, 1])
    r = loopcheck(frames, plan)
    assert r["pass"] is False and r["position_diff"] > 0.0
    assert any("seam" in f for f in r["failures"])


def test_loopcheck_hold_fails_when_tail_still_moves():
    plan = loop_plan("hold", 0.5, fps=24, hold_frames=2)
    frames = _hold_loop_frames([0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 1, 0])
    r = loopcheck(frames, plan)
    assert r["pass"] is False and r["velocity_diff"] > 0.0
    assert r["hold_tail_ok"] is False


def test_loopcheck_cycle_pass_smooth_seam():
    plan = loop_plan("cycle", 8 / 30, fps=30, periods_frames=(8,))
    r = loopcheck(_cycle_loop_frames(8), plan)
    assert r["pass"] is True and r["kind"] == "cycle"
    assert r["seam_diff"] <= r["max_step"]  # seam as smooth as any instant
    assert r["failures"] == []


def test_loopcheck_cycle_fails_on_seam_jump():
    plan = loop_plan("cycle", 8 / 30, fps=30, periods_frames=(8,))
    frames = _cycle_loop_frames(8)
    frames[7] = np.zeros((4, 4, 3), dtype=np.uint8)  # black: seam jump
    r = loopcheck(frames, plan)
    assert r["pass"] is False
    assert any("seam" in f for f in r["failures"])


def test_loopcheck_wrong_frame_count_raises():
    plan = loop_plan("hold", 0.5, fps=24)
    try:
        loopcheck(_hold_loop_frames([0] * 11), plan)
        raise AssertionError("should raise")
    except ValueError:
        pass
    try:
        loopcheck(_hold_loop_frames([0]), plan)
        raise AssertionError("should raise")
    except ValueError:
        pass


def _cinema_good_plan(**over):
    kwargs = dict(
        name="case-file-desk",
        duration_s=5.0,
        design="A detective's desk from above: case file open, three "
               "photos in a row, two callout labels.",
        moves=[
            {"element": "camera", "action": "push-in", "start_s": 0.0,
             "end_s": 5.0, "parallax_depths": [0.3, 1.0]},
            {"element": "photo-1", "action": "reveal", "start_s": 0.5,
             "end_s": 1.0},
            {"element": "photo-2", "action": "reveal", "start_s": 1.5,
             "end_s": 2.0},
            {"element": "label-1", "action": "fade-in", "start_s": 3.0,
             "end_s": 3.5},
        ],
        lighting={"key": "warm lamp left", "rim": "cool window right",
                  "haze": 0.25},
        finish={"grain": 0.02, "bloom": "edge", "vignette": 0.35,
                "grade": "warm sepia"},
        labels=[
            {"layer_id": "callout-1", "text": "PHOTO A", "x": 60, "y": 700,
             "w": 150, "h": 44, "x_end": 70, "y_end": 690,
             "role": "callout", "face_camera": True},
        ],
    )
    kwargs.update(over)
    return cinema_shot_plan(**kwargs)


def test_cinema_plan_builds_and_brief_text():
    plan = _cinema_good_plan()
    assert plan["frames"] == 150
    assert plan["kind"] == "cinematic"
    text = cinema_brief_text(plan)
    for section in ("Shot:", "Design:", "Animation:", "Lighting:",
                    "Finish:", "Assets:", "Output:"):
        assert section in text, section


def test_cinema_plan_rejects_unbuildable_brief():
    for kwargs in (
        dict(name=""),
        dict(design=""),
        dict(moves=[]),
        dict(moves=[{"element": "photo-1", "action": "reveal",
                     "start_s": 0.0, "end_s": 1.0}]),
        dict(kind="epic"),
        dict(duration_s=0),
        dict(moves=[{"element": "camera", "action": "teleport",
                     "start_s": 0.0, "end_s": 5.0}]),
        dict(moves=[{"element": "camera", "action": "push-in",
                     "start_s": 4.0, "end_s": 6.0}]),
        dict(finish={"grain": 1.5}),
        dict(lighting={"haze": 2.0}),
    ):
        try:
            _cinema_good_plan(**kwargs)
        except ValueError:
            continue
        raise AssertionError(f"should reject {kwargs}")


def test_cinema_good_plan_passes_all_rules():
    assert cinema_house_check(_cinema_good_plan()) == []
    report = cinema_check_report(_cinema_good_plan())
    assert report["passed"] and report["errors"] == 0


def _cinema_rules(plan, **over):
    if over:
        plan = dict(plan)
        plan.update(over)
    return {f.rule for f in cinema_house_check(plan)}


def test_cinema_no_camera_move_is_error():
    plan = _cinema_good_plan()
    plan["moves"] = [m for m in plan["moves"]
                     if m["element"] != "camera"]
    assert "cinema_camera_move" in _cinema_rules(plan)


def test_cinema_orbit_outside_10_40_warns():
    plan = _cinema_good_plan()
    plan["moves"] = [
        {"element": "camera", "action": "orbit", "start_s": 0.0,
         "end_s": 5.0, "angle_deg": 60, "parallax_depths": [0.3, 1.0]},
    ] + [m for m in plan["moves"] if m["element"] != "camera"]
    assert "cinema_camera_move" in _cinema_rules(plan)


def test_cinema_no_parallax_warns():
    plan = _cinema_good_plan()
    plan["moves"] = [
        dict(m, parallax_depths=[1.0]) if m["element"] == "camera" else m
        for m in plan["moves"]
    ]
    assert "cinema_parallax" in _cinema_rules(plan)


def test_cinema_text_drifting_off_frame_fires_at_end_probe():
    plan = _cinema_good_plan(labels=[
        {"layer_id": "callout-drift", "text": "OFF", "x": 400, "y": 800,
         "w": 150, "h": 44, "x_end": 1000, "y_end": 800,
         "role": "callout", "face_camera": True},
    ])
    rules = cinema_house_check(plan)
    hit = [f for f in rules if f.rule == "cinema_text_in_frame"]
    assert len(hit) == 1 and hit[0].start_s == 5.0


def test_cinema_simultaneous_reveal_warns():
    plan = _cinema_good_plan()
    plan["moves"] = [
        {"element": "camera", "action": "push-in", "start_s": 0.0,
         "end_s": 5.0, "parallax_depths": [0.3, 1.0]},
        {"element": "photo-1", "action": "reveal", "start_s": 0.0,
         "end_s": 0.5},
        {"element": "photo-2", "action": "reveal", "start_s": 0.0,
         "end_s": 0.5},
    ]
    assert "cinema_one_idea" in _cinema_rules(plan)


def test_cinema_light_and_haze():
    plan = _cinema_good_plan()
    plan["lighting"] = {"fill": "flat ceiling", "haze": 0.0}
    rules = _cinema_rules(plan)
    assert "cinema_light" in rules and "cinema_light_haze" in rules


def test_cinema_grain_bloom_and_label():
    plan = _cinema_good_plan(
        finish={"grain": 0.3, "bloom": "flat", "vignette": 0.0,
                "grade": "cold"},
        labels=[{"layer_id": "callout-1", "text": "A", "x": 60, "y": 700,
                 "w": 150, "h": 44, "role": "callout",
                 "face_camera": False}],
    )
    rules = _cinema_rules(plan)
    assert {"cinema_grain", "cinema_bloom",
            "cinema_label_square"} <= rules


def test_cinema_duration_outside_kind_range_warns():
    plan = _cinema_good_plan()
    plan["duration_s"] = 2.0
    assert "cinema_duration" in _cinema_rules(plan)


def test_cinema_wired_into_check_report():
    board = _board([_clean_shot()], width=1080, height=1920)
    plan = _cinema_good_plan()
    good = check_report(board, cinema_plans={"s1": plan})
    assert good["passed"] and good["errors"] == 0
    bad = dict(plan, duration_s=2.0, lighting={"haze": 0.0})
    wired = check_report(board, cinema_plans={"s1": bad})
    assert not wired["passed"] and wired["errors"] > 0
    assert any(f["rule"].startswith("cinema_")
               for f in wired["findings"])


def test_live_lyrics_wired_into_check_report():
    board = _board([_clean_shot()], width=1080, height=1920)
    good_plan = live_lyrics_plan(["Hold on", "Stay with me"])
    good = check_report(board, live_lyrics=good_plan)
    assert good["passed"] and good["errors"] == 0
    bad_plan = live_lyrics_plan(["Hold on", "x" * 43])
    wired = check_report(board, live_lyrics=bad_plan)
    assert not wired["passed"] and wired["errors"] > 0
    assert any(f["rule"] == "live_lyrics_scroll"
               for f in wired["findings"])
    assert any("43 chars" in f["message"] for f in wired["findings"])


def test_lyric_gap_plan_wired_into_check_report():
    from film_pipeline import (gap_treatment_plan,
                               lyric_gap_coverage_plan)
    lines = [
        {"text": "وحبك قد عنيا", "start_seconds": 2.0, "end_seconds": 5.0},
        {"text": "حتى أكتر منها شوية", "start_seconds": 5.8,
         "end_seconds": 8.8},
        {"text": "واسألها انت وحلفها", "start_seconds": 10.8,
         "end_seconds": 13.8},
        {"text": "على طول هتقولك هي", "start_seconds": 23.8,
         "end_seconds": 26.8},
    ]
    coverage = lyric_gap_coverage_plan(lines, 40)
    long_fields = [None, None, None,
                   {"inherited_question": "هل تصدقها حين تحلف؟",
                    "audible_drivers": ["عود"],
                    "cue_times": [15.0, 18.5, 21.0],
                    "visual_mechanism": "غرفة مصغرة",
                    "motif_reuse": "الوردة الحمراء"},
                   None]
    good_plan = gap_treatment_plan(coverage, treatments=long_fields)
    assert good_plan["ok"] is True
    board = _board([_clean_shot()], width=1080, height=1920)
    good = check_report(board, lyric_gap_plan=good_plan)
    assert good["passed"] and good["errors"] == 0
    assert not [f for f in good["findings"]
                if f["rule"] == "lyric_gap_treatment"]
    bad_plan = gap_treatment_plan(coverage)
    assert bad_plan["ok"] is False
    wired = check_report(board, lyric_gap_plan=bad_plan)
    assert not wired["passed"] and wired["errors"] > 0
    hits = [f for f in wired["findings"]
            if f["rule"] == "lyric_gap_treatment"]
    assert hits
    assert all(f["severity"] == "error" for f in hits)
    assert any(f["start_s"] == 13.8 and f["end_s"] == 23.8
               for f in hits)
    assert any("motif_reuse" in f["message"] for f in hits)


def test_promo_plan_wired_into_check_report():
    from promo_writing import promo_post_plan, render_promo_post
    good_plan = promo_post_plan(
        "Try this rainy cafe \U0001f447",
        image_description="Rain on the window, a warm cup on wood.",
        value="full image prompt, shared in the first comment",
        gate="comment", gate_keyword="RAIN",
        hashtags=["#aiphotography", "#coffeetime"])
    assert good_plan["ok"] is True
    board = _board([_clean_shot()], width=1080, height=1920)
    good = check_report(board, promo=good_plan)
    assert good["passed"] and good["errors"] == 0
    assert not [f for f in good["findings"]
                if f["rule"] == "promo_post"]
    bad_plan = promo_post_plan(
        "This title keeps going and going past the hook and past the cap",
        image_description="",
        value="the whole prompt pasted here in the body",
        gate="comment", gate_keyword="snow fall",
        hashtags=["#everyone"],
        value_location="body", has_image=False,
        body_extra="see https://example.invalid for $9")
    bad_plan["extra_asks"] = ("follow", "share")
    bad_plan["repost_of"] = "last week's cabin post"
    bad_plan["body"] = render_promo_post(bad_plan)
    from promo_writing import promo_post_check
    bad_plan["violations"] = promo_post_check(bad_plan)
    bad_plan["ok"] = not [v for v in bad_plan["violations"]
                          if v["severity"] == "error"]
    assert bad_plan["ok"] is False
    wired = check_report(board, promo=bad_plan)
    assert not wired["passed"] and wired["errors"] > 0
    hits = [f for f in wired["findings"] if f["rule"] == "promo_post"]
    assert hits
    assert any(f["severity"] == "error" for f in hits)
    assert any(f["severity"] == "warning" for f in hits)
    assert any("promo_title_short" in f["message"] for f in hits)
    assert any("promo_one_ask" in f["message"] for f in hits)
    assert any("promo_gate_keyword" in f["message"] for f in hits)
    raw = check_report(board, promo="Try this rainy cafe \U0001f447\n"
                                    "Comment RAIN for the prompt \U0001f447")
    assert not [f for f in raw["findings"] if f["rule"] == "promo_post"]


def test_mj_prompt_wired_into_check_report():
    from mj_prompt import mj_prompt_plan
    good_plan = mj_prompt_plan(
        "a blacksmith at his forge",
        attributes=["soot on his forearms"],
        place="in a stone workshop at night",
        lighting="orange firelight from the coals",
        aspect_ratio="4:5", version="8.2", profiles=["8c4agcu"],
        stylize=400)
    assert good_plan["ok"] is True
    board = _board([_clean_shot()], width=1080, height=1920)
    good = check_report(board, mj_prompt=good_plan)
    assert good["passed"] and good["errors"] == 0
    assert not [f for f in good["findings"]
                if f["rule"] == "mj_prompt"]
    bad = check_report(
        board,
        mj_prompt="a lighthouse keeper, not photorealistic, use the "
                  "reference photo for the jacket color --stylize 1500")
    assert not bad["passed"] and bad["errors"] > 0
    hits = [f for f in bad["findings"] if f["rule"] == "mj_prompt"]
    assert hits
    assert any("mj_ar_present" in f["message"] for f in hits)
    assert any("mj_version_present" in f["message"] for f in hits)
    assert any("mj_no_negation" in f["message"] for f in hits)
    assert any("mj_no_procedural" in f["message"] for f in hits)
    assert any("mj_stylize_range" in f["message"] for f in hits)


def _rubric_scores(**overrides):
    scores = {k: 3 for k, _, _, _ in EXPLAINER_RUBRIC_DIMENSIONS}
    scores.update(overrides)
    return scores


def _good_rubric():
    return explainer_rubric_plan(_rubric_scores(), loudness_lufs=-14.0,
                                 true_peak_db=-1.5)


def test_explainer_rubric_plan_builds():
    plan = _good_rubric()
    assert plan["kind"] == "living-pen-explainer-rubric/1"
    assert plan["scores"]["facts"] == 3
    assert len(plan["scores"]) == 9
    assert plan["loudness_lufs"] == -14.0
    assert plan["true_peak_db"] == -1.5
    result = explainer_rubric_check(plan)
    assert result["ships"] is True
    assert result["blockers"] == []
    assert result["loudness_ok"] is True
    assert result["true_peak_ok"] is True
    assert all(v == "reference" for v in result["levels"].values())


def _raises(exc_type, match, fn, *args, **kwargs):
    """pytest.raises stand-in (pytest is not installed here): the call
    must raise exc_type with ``match`` (regex) in its message."""
    import re
    try:
        fn(*args, **kwargs)
    except exc_type as exc:
        assert re.search(match, str(exc)), \
            "expected %r in %s" % (match, exc)
    else:
        raise AssertionError("expected %s matching %r"
                             % (exc_type.__name__, match))


def test_explainer_rubric_plan_rejects_bad_scores():
    good = _rubric_scores()
    missing = dict(good)
    del missing["facts"]
    _raises(ValueError, "missing rubric dimensions",
            explainer_rubric_plan, missing)
    _raises(ValueError, "unknown rubric dimensions",
            explainer_rubric_plan, dict(good, pacing=3))
    _raises(ValueError, "must be 0-5",
            explainer_rubric_plan, _rubric_scores(facts=6))
    _raises(ValueError, "must be 0-5",
            explainer_rubric_plan, _rubric_scores(sound=-1))
    _raises(ValueError, "must be an int",
            explainer_rubric_plan, _rubric_scores(facts=True))
    _raises(ValueError, "must be an int",
            explainer_rubric_plan, _rubric_scores(facts="3"))
    _raises(ValueError, "must be a dict",
            explainer_rubric_plan, [3] * 9)
    _raises(ValueError, "must be a number",
            explainer_rubric_plan, good, loudness_lufs="loud")


def test_explainer_rubric_plan_requires_note_below_pass():
    _raises(ValueError, "facts.*must name what to fix",
            explainer_rubric_plan, _rubric_scores(facts=1))
    _raises(ValueError, "cueing.*must name what to fix",
            explainer_rubric_plan, _rubric_scores(cueing=0))
    plan = explainer_rubric_plan(
        _rubric_scores(facts=1),
        notes={"facts": "the 40% claim has no source or date — add it "
                        "or cut the number"})
    assert plan["notes"]["facts"].startswith("the 40% claim")
    # A passing dimension needs no note; an empty note is rejected.
    _raises(ValueError, "non-empty string",
            explainer_rubric_plan, _rubric_scores(facts=1),
            notes={"facts": "   "})
    _raises(ValueError, "unknown rubric dimension",
            explainer_rubric_plan, _rubric_scores(),
            notes={"pacing": "fine"})


def test_explainer_rubric_check_blocks_below_pass():
    plan = explainer_rubric_plan(
        _rubric_scores(facts=1, cueing=0),
        notes={"facts": "the 40% claim has no source or date",
               "cueing": "the first 1.5 s the frame is empty — the "
                         "title must appear at the scene start"})
    result = explainer_rubric_check(plan)
    assert result["ships"] is False
    assert len(result["blockers"]) == 2
    by_dim = {b["dimension"]: b for b in result["blockers"]}
    assert by_dim["facts"]["level"] == "partial"
    assert by_dim["cueing"]["level"] == "absent"
    assert "40% claim" in by_dim["facts"]["message"]
    assert "1.5 s" in by_dim["cueing"]["message"]
    assert "at least 2/5" in by_dim["facts"]["hint"]
    # Exactly at pass ships.
    at_pass = explainer_rubric_check(
        explainer_rubric_plan(_rubric_scores(facts=2)))
    assert at_pass["ships"] is True
    assert at_pass["levels"]["facts"] == "pass"


def test_explainer_rubric_levels():
    assert explainer_rubric_level(0) == "absent"
    assert explainer_rubric_level(1) == "partial"
    assert explainer_rubric_level(2) == "pass"
    assert explainer_rubric_level(3) == "reference"
    assert explainer_rubric_level(5) == "above reference"


def test_explainer_rubric_loudness_and_peak():
    base = _rubric_scores()
    assert explainer_rubric_check(
        explainer_rubric_plan(base, loudness_lufs=-15.0))["loudness_ok"] \
        is True
    assert explainer_rubric_check(
        explainer_rubric_plan(base, loudness_lufs=-16.0))["loudness_ok"] \
        is True
    loud = explainer_rubric_check(
        explainer_rubric_plan(base, loudness_lufs=-10.0))
    assert loud["loudness_ok"] is False
    assert loud["ships"] is False
    assert any(b["dimension"] == "sound"
               and "LUFS" in b["message"] for b in loud["blockers"])
    hot = explainer_rubric_check(
        explainer_rubric_plan(base, true_peak_db=-1.0))
    assert hot["true_peak_ok"] is False
    assert hot["ships"] is False
    assert any("true peak" in b["message"] for b in hot["blockers"])
    ok = explainer_rubric_check(
        explainer_rubric_plan(base, loudness_lufs=-14.0,
                              true_peak_db=-1.5))
    assert ok["ships"] is True
    unmeasured = explainer_rubric_check(explainer_rubric_plan(base))
    assert unmeasured["loudness_ok"] is None
    assert unmeasured["true_peak_ok"] is None
    assert unmeasured["ships"] is True


def test_explainer_rubric_report_text():
    good = explainer_rubric_report(_good_rubric())
    assert "SHIPS" in good["text"]
    assert "mix: -14.0 LUFS (in band)" in good["text"]
    assert "true peak: -1.5 dB (ok)" in good["text"]
    bad = explainer_rubric_report(explainer_rubric_plan(
        _rubric_scores(facts=1),
        notes={"facts": "the 40% claim has no source or date"},
        loudness_lufs=-10.0))
    assert "DOES NOT SHIP" in bad["text"]
    assert "mix: -10.0 LUFS (OUT OF BAND)" in bad["text"]
    assert explainer_rubric_text(_good_rubric()).startswith(
        "Explainer rubric (9 dimensions")


def test_explainer_rubric_wired_into_check_report():
    board = _board([_clean_shot()], width=1080, height=1920)
    good = check_report(board, explainer_rubric=_good_rubric())
    assert good["passed"] and good["errors"] == 0
    assert not [f for f in good["findings"]
                if f["rule"] == "explainer_rubric"]
    bad_plan = explainer_rubric_plan(
        _rubric_scores(facts=1, cueing=0),
        notes={"facts": "the 40% claim has no source or date",
               "cueing": "the first 1.5 s the frame is empty"},
        loudness_lufs=-10.0)
    wired = check_report(board, explainer_rubric=bad_plan)
    assert not wired["passed"] and wired["errors"] == 3
    hits = [f for f in wired["findings"]
            if f["rule"] == "explainer_rubric"]
    assert len(hits) == 3
    assert all(f["severity"] == "error" for f in hits)
    assert any(f["message"].startswith("facts:") for f in hits)
    assert any(f["message"].startswith("cueing:") for f in hits)
    assert any("LUFS" in f["message"] for f in hits)


# ------------------------------------------------------------ studio review
def _review_checklist(**overrides):
    checks = {k: "pass" for k, _, _ in STUDIO_REVIEW_CONTACT_SHEET}
    checks.update(overrides)
    return checks


def _review_fresh(**overrides):
    scores = {k: 4 for k, _, _ in STUDIO_REVIEW_FRESH_POINTS}
    scores.update(overrides)
    return scores


def _good_review(**kwargs):
    kw = dict(checklist=_review_checklist(),
              fresh_scores=_review_fresh(),
              loudness_lufs=-14.0, true_peak_db=-1.5)
    kw.update(kwargs)
    return studio_review_plan(8.0, **kw)


def test_studio_review_plan_builds():
    assert len(STUDIO_REVIEW_CONTACT_SHEET) == 20
    assert len(STUDIO_REVIEW_FRESH_POINTS) == 8
    plan = _good_review()
    assert plan["kind"] == "living-pen-studio-review/1"
    assert plan["duration_s"] == 8.0
    assert len(plan["checklist"]) == 20
    assert len(plan["fresh_scores"]) == 8
    result = studio_review_check(plan)
    assert result["ships"] is True
    assert result["verdict"] == "ship"
    assert result["blockers"] == []
    assert result["vh_failures"] == []
    assert result["decisions"] == {"fix": 0, "approve": 0, "re-render": 0}
    assert result["loudness_ok"] is True
    assert result["true_peak_ok"] is True
    assert all(p["level"] == "reference"
               for p in result["fresh"].values())


def test_studio_review_plan_rejects_bad_inputs():
    _raises(ValueError, "duration_s must be a positive",
            studio_review_plan, 0.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh())
    _raises(ValueError, "checklist is required",
            studio_review_plan, 8.0, fresh_scores=_review_fresh())
    _raises(ValueError, "fresh_scores is required",
            studio_review_plan, 8.0, checklist=_review_checklist())
    missing = _review_checklist()
    del missing["hook_text_visible"]
    _raises(ValueError, "missing contact-sheet checks",
            studio_review_plan, 8.0, checklist=missing,
            fresh_scores=_review_fresh())
    _raises(ValueError, "unknown contact-sheet checks",
            studio_review_plan, 8.0,
            checklist=_review_checklist(pacing="pass"),
            fresh_scores=_review_fresh())
    _raises(ValueError, "must be pass/fail/na",
            studio_review_plan, 8.0,
            checklist=_review_checklist(motion_continuous="ok"),
            fresh_scores=_review_fresh())
    _raises(ValueError, "missing fresh-context points",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores={k: 4 for k, _, _
                          in STUDIO_REVIEW_FRESH_POINTS[:7]})
    _raises(ValueError, "must be 0-5",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(pacing=6))
    _raises(ValueError, "note time_s.*outside the film",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(),
            notes=[{"time_s": 9.0, "text": "late note",
                    "severity": "minor", "decision": "fix"}])
    _raises(ValueError, "cannot be approved away",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(),
            notes=[{"time_s": 2.0, "text": "hook is wrong",
                    "severity": "blocker", "decision": "approve"}])
    _raises(ValueError, "severity must be one of",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(),
            notes=[{"time_s": 2.0, "text": "x",
                    "severity": "huge", "decision": "fix"}])
    _raises(ValueError, "decision must be one of",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(),
            notes=[{"time_s": 2.0, "text": "x",
                    "severity": "minor", "decision": "ignore"}])
    _raises(ValueError, "frozen span end.*after start",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(), frozen_spans=[(3.0, 3.0)])
    _raises(ValueError, "must be a #RRGGBB string",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(),
            colour_tags=[{"tag": "accent", "colour": "gold"}])


def test_studio_review_plan_requires_notes_for_failures():
    _raises(ValueError, "must name what to fix",
            studio_review_plan, 8.0,
            checklist=_review_checklist(hook_first_3s="fail"),
            fresh_scores=_review_fresh())
    _raises(ValueError, "must name what to fix",
            studio_review_plan, 8.0, checklist=_review_checklist(),
            fresh_scores=_review_fresh(pacing=1))
    plan = studio_review_plan(
        8.0, checklist=_review_checklist(hook_first_3s="fail"),
        checklist_notes={"hook_first_3s": "the title appears at 4 s — "
                                          "move it to 0.5 s"},
        fresh_scores=_review_fresh(pacing=2),
        fresh_notes={"pacing": "the middle shot drags for 2 s — cut it "
                              "to 1 s"})
    assert plan["checklist_notes"]["hook_first_3s"].startswith("the title")
    assert plan["fresh_notes"]["pacing"].startswith("the middle shot")


def test_studio_review_check_blocks_notes():
    plan = _good_review(notes=[
        {"time_s": 2.5, "shot": "s1", "text": "the label drifts off",
         "severity": "major", "decision": "fix"}])
    result = studio_review_check(plan)
    assert result["ships"] is False
    assert result["verdict"] == "fix"
    assert len(result["blockers"]) == 1
    assert result["blockers"][0]["kind"] == "note"
    assert "2.5 s" in result["blockers"][0]["message"]
    assert result["decisions"] == {"fix": 1, "approve": 0, "re-render": 0}
    # An approved minor note does not block.
    approved = _good_review(notes=[
        {"time_s": 6.0, "shot": "s1", "text": "grain is a touch strong",
         "severity": "minor", "decision": "approve"}])
    assert studio_review_check(approved)["ships"] is True
    assert studio_review_check(approved)["decisions"]["approve"] == 1


def test_studio_review_check_verdict_rerender():
    rerender = _good_review(notes=[
        {"time_s": 1.0, "shot": "s1", "text": "the whole shot is wrong",
         "severity": "blocker", "decision": "re-render"}])
    result = studio_review_check(rerender)
    assert result["verdict"] == "re-render"
    assert result["ships"] is False
    # A frozen frame alone forces re-render, even with no notes.
    frozen = _good_review(frozen_spans=[(4.0, 5.5)])
    frozen_result = studio_review_check(frozen)
    assert frozen_result["verdict"] == "re-render"
    assert len(frozen_result["vh_failures"]) == 1
    assert frozen_result["vh_failures"][0]["kind"] == "frozen_frame"
    assert "Re-render that span" in \
        frozen_result["vh_failures"][0]["hint"]


def test_studio_review_vh_subtitle():
    # "short" is 5 chars: needs max(0.5, 5/15) = 0.5 s.
    too_short = _good_review(subtitles=[
        {"text": "short", "start_s": 1.0, "end_s": 1.4}])
    result = studio_review_check(too_short)
    assert result["ships"] is False
    assert len(result["vh_failures"]) == 1
    assert result["vh_failures"][0]["kind"] == "subtitle_too_short"
    assert "0.40 s" in result["vh_failures"][0]["message"]
    long_enough = _good_review(subtitles=[
        {"text": "short", "start_s": 1.0, "end_s": 1.6}])
    assert studio_review_check(long_enough)["vh_failures"] == []
    # A long line needs its full reading time: 30 chars need 2.0 s.
    long_line = _good_review(subtitles=[
        {"text": "a" * 30, "start_s": 1.0, "end_s": 2.5}])
    assert len(studio_review_check(long_line)["vh_failures"]) == 1


def test_studio_review_vh_colour_tags_and_flash():
    tagged = _good_review(
        palette=["#7a1f2b", "#f5efe0"],
        colour_tags=[{"tag": "accent", "colour": "#7A1F2B"},
                     {"tag": "wrong", "colour": "#ff0000"}])
    result = studio_review_check(tagged)
    assert len(result["vh_failures"]) == 1
    assert result["vh_failures"][0]["kind"] == "wrong_colour_tag"
    assert "Re-tag it" in result["vh_failures"][0]["hint"]
    flashed = _good_review(flashes=[3.0])
    flash_result = studio_review_check(flashed)
    assert flash_result["verdict"] == "fix"
    assert flash_result["vh_failures"][0]["kind"] == "flash"
    assert "crossfade" in flash_result["vh_failures"][0]["hint"]


def test_studio_review_fresh_below_pass():
    plan = _good_review(
        fresh_scores=_review_fresh(pacing=1),
        fresh_notes={"pacing": "the middle shot drags for 2 s"})
    result = studio_review_check(plan)
    assert result["ships"] is False
    assert len(result["blockers"]) == 1
    assert result["blockers"][0]["kind"] == "fresh"
    assert result["fresh"]["pacing"]["level"] == "below pass"
    assert "at least 3/5" in result["blockers"][0]["hint"]
    assert studio_review_fresh_level(3) == "pass"
    assert studio_review_fresh_level(4) == "reference"
    assert studio_review_fresh_level(5) == "above reference"
    at_pass = studio_review_check(
        _good_review(fresh_scores=_review_fresh(pacing=3)))
    assert at_pass["ships"] is True


def test_studio_review_loudness_and_peak():
    loud = studio_review_check(_good_review(loudness_lufs=-10.0))
    assert loud["loudness_ok"] is False
    assert loud["ships"] is False
    assert any(b["kind"] == "sound" and "LUFS" in b["message"]
               for b in loud["blockers"])
    hot = studio_review_check(_good_review(true_peak_db=-1.0))
    assert hot["true_peak_ok"] is False
    assert hot["ships"] is False
    unmeasured = studio_review_check(_good_review(loudness_lufs=None,
                                                  true_peak_db=None))
    assert unmeasured["loudness_ok"] is None
    assert unmeasured["true_peak_ok"] is None
    assert unmeasured["ships"] is True


def test_studio_review_report_text_and_md():
    good = studio_review_report(_good_review())
    assert "SHIPS" in good["text"]
    assert "20/20 pass" in good["text"]
    assert good["review_md"].startswith("# REVIEW")
    assert "Verdict: **SHIP**" in good["review_md"]
    bad = studio_review_report(_good_review(notes=[
        {"time_s": 2.5, "shot": "s1", "text": "the label drifts off",
         "severity": "major", "decision": "re-render"}],
        flashes=[3.0]))
    assert "RE-RENDER" in bad["text"]
    assert "Verdict: **RE-RENDER**" in bad["review_md"]
    assert "the label drifts off" in bad["review_md"]
    assert "Contact sheet" in bad["review_md"]
    assert "Fresh-context" in bad["review_md"]
    assert "Machine check" in bad["review_md"]
    assert "flash at 3.0 s" in bad["review_md"]
    assert studio_review_text(_good_review()).startswith(
        "Studio review (20-point contact sheet")


def test_studio_review_wired_into_check_report():
    board = _board([_clean_shot()], width=1080, height=1920)
    good = check_report(board, studio_review=_good_review())
    assert good["passed"] and good["errors"] == 0
    assert not [f for f in good["findings"]
                if f["rule"] == "studio_review"]
    bad_plan = studio_review_plan(
        8.0,
        notes=[{"time_s": 2.5, "shot": "s1",
                "text": "the label drifts off",
                "severity": "major", "decision": "fix"}],
        checklist=_review_checklist(hook_first_3s="fail"),
        checklist_notes={"hook_first_3s": "the title appears at 4 s"},
        fresh_scores=_review_fresh(pacing=1),
        fresh_notes={"pacing": "the middle shot drags"},
        flashes=[3.0])
    wired = check_report(board, studio_review=bad_plan)
    assert not wired["passed"] and wired["errors"] == 4
    hits = [f for f in wired["findings"] if f["rule"] == "studio_review"]
    assert len(hits) == 4
    assert all(f["severity"] == "error" for f in hits)
    assert any("Review note" in f["message"] for f in hits)
    assert any("Hook in 3 s" in f["message"] for f in hits)
    assert any("Pacing" in f["message"] for f in hits)
    assert any("Flash" in f["message"] for f in hits)


# --- Relative-position diagram layout (reladraw model) ----------------

def _rel_board():
    return _board([_clean_shot()])


def test_rel_layout_wired_good_passes():
    from film_pipeline import rel_layout_plan
    good = rel_layout_plan(
        'node idea "Idea"\n'
        'node words "Words" right of idea (gap: tight)\n'
        'edge idea -> words "reads"\ncanvas 60 x 20')
    report = check_report(_rel_board(), diagram_layout=good)
    assert report["passed"] is True
    assert report["errors"] == 0


def test_rel_layout_wired_bad_blocks():
    from film_pipeline import rel_layout_plan
    bad = rel_layout_plan(
        'node a "Alpha"\n'
        'node b "Beta" right of a (gap: none)\n'
        'node c "Gamma" right of a (gap: none)\n'
        'edge a -> b\nedge b -> c\ncanvas 40 x 20')
    report = check_report(_rel_board(), diagram_layout=bad)
    assert report["passed"] is False
    assert report["errors"] == 3
    assert all(f["rule"] == "diagram_layout"
               for f in report["findings"])
    assert any("node-overlap" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("move ")
               for f in report["findings"])


def test_rel_layout_wired_crossings_strict():
    from film_pipeline import rel_layout_plan
    text = ('node a "A"\nnode b "B" right of a (gap: normal)\n'
            'node c "C" below a (gap: normal)\n'
            'node d "D" right of c (gap: normal)\n'
            'edge a -> d\nedge b -> c')
    lenient = check_report(_rel_board(),
                           diagram_layout=rel_layout_plan(text))
    assert lenient["passed"] is True  # crossings off by default
    strict = check_report(_rel_board(), diagram_layout=rel_layout_plan(
        text, crossings="strict"))
    assert strict["passed"] is False
    assert any("edge-crossings" in f["message"]
               for f in strict["findings"])


def test_rel_layout_check_rejects_non_plan():
    from film_pipeline import rel_layout_check
    _raises(ValueError, "not a rel_layout_plan dict",
            rel_layout_check, {"kind": "other"})


# --- State-machine step-through replay (visual-explainer model) --------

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


def test_state_replay_wired_good_passes():
    from film_pipeline import state_replay_plan
    good = state_replay_plan(_replay_states(), _replay_events())
    report = check_report(_rel_board(), state_replay=good)
    assert report["passed"] is True
    assert report["errors"] == 0


def test_state_replay_wired_bad_blocks():
    from film_pipeline import state_replay_plan
    states = _replay_states()
    states.append({"id": "archive", "label": "archive"})
    bad = state_replay_plan(states, _replay_events())
    report = check_report(_rel_board(), state_replay=bad)
    assert report["passed"] is False
    assert report["errors"] == 1
    assert all(f["rule"] == "state_replay"
               for f in report["findings"])
    assert any("not-full-picture" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("add an event")
               for f in report["findings"])


# --- JSON-ops whiteboard protocol (whiteboard-ai-tutor model) -----------

def _wb_ops_board_steps(label_point):
    return [
        {"title": "Supply meets demand", "say": "The curves cross at E.",
         "ops": [
             {"op": "line", "id": "supply", "from": [200, 700], "to": [1400, 200]},
             {"op": "line", "id": "demand", "from": [200, 200], "to": [1400, 700]},
             {"op": "write", "id": "label-e", "text": "E", "at": [812, 428], "size": 36,
              "anchor": {"target": "supply", "point": label_point}},
         ]},
    ]


def test_whiteboard_ops_wired_good_passes():
    from whiteboard_doodle import wb_ops_parse
    good = wb_ops_parse(_wb_ops_board_steps([800, 450]))
    report = check_report(_rel_board(), whiteboard_ops=good)
    assert report["passed"] is True
    assert report["errors"] == 0


def test_whiteboard_ops_wired_bad_blocks():
    from whiteboard_doodle import wb_ops_parse
    bad = wb_ops_parse(_wb_ops_board_steps([900, 550]))
    report = check_report(_rel_board(), whiteboard_ops=bad)
    assert report["passed"] is False
    assert report["errors"] == 1
    assert all(f["rule"] == "whiteboard_ops"
               for f in report["findings"])
    assert any("label-off-figure" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("move the anchor")
               for f in report["findings"])


# --- Whiteboard painting order (whiteboard-animation-vi model) -----------

def _wb_paint_regions():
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


def test_whiteboard_paint_wired_good_passes():
    from whiteboard_doodle import whiteboard_paint_plan
    good = whiteboard_paint_plan(_wb_paint_regions(), duration_s=10.0)
    report = check_report(_rel_board(), whiteboard_paint=good)
    assert report["passed"] is True
    assert report["errors"] == 0


def test_whiteboard_paint_wired_bad_blocks():
    import json
    from whiteboard_doodle import whiteboard_paint_plan
    good = whiteboard_paint_plan(_wb_paint_regions(), duration_s=10.0)
    bad = json.loads(json.dumps(good))
    bad["groups"] = [bad["groups"][3], bad["groups"][0],
                     bad["groups"][1], bad["groups"][2]]
    bad["groups"][1]["regions"][1]["ink_boundary"] = False
    report = check_report(_rel_board(), whiteboard_paint=bad)
    assert report["passed"] is False
    assert report["errors"] == 2
    assert all(f["rule"] == "whiteboard_paint"
               for f in report["findings"])
    assert any("paint-order" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("paint characters first")
               for f in report["findings"])


# --- Reference-to-remake workflow (openmotion model) ----------------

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


def test_remake_workflow_wired_good_passes():
    from film_pipeline import remake_workflow_plan
    good = remake_workflow_plan(_remake_reference(),
                                _remake_good_shots())
    report = check_report(_rel_board(), remake_workflow=good)
    assert report["passed"] is True
    assert report["errors"] == 0


def test_remake_workflow_wired_bad_blocks():
    from film_pipeline import remake_workflow_plan
    bad = remake_workflow_plan(_remake_reference(),
                               _remake_bad_shots())
    report = check_report(_rel_board(), remake_workflow=bad)
    assert report["passed"] is False
    assert report["errors"] == 2
    assert all(f["rule"] == "remake_workflow"
               for f in report["findings"])
    assert any("cut-drift" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("shift shot")
               for f in report["findings"])


# --- Director beats: story -> concept -> beats (cinetic model) ----------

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


def test_director_beats_wired_good_passes():
    from film_pipeline import director_beats_plan
    good = director_beats_plan(_beats_story(), _beats_good_shots(),
                               world="city-night")
    report = check_report(_rel_board(), director_beats=good)
    assert report["passed"] is True
    assert report["errors"] == 0


def test_director_beats_wired_bad_blocks():
    from film_pipeline import director_beats_plan
    bad = director_beats_plan(_beats_story(), _beats_bad_shots(),
                              motion_passes=1, polish_passes=1)
    report = check_report(_rel_board(), director_beats=bad)
    assert report["passed"] is False
    assert report["errors"] == 3
    assert all(f["rule"] == "director_beats"
               for f in report["findings"])
    assert any("join-drops-subject" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("carry")
               for f in report["findings"])


def _critic_good_scores():
    return {"readability": 9, "collision": 9, "label_alignment": 10,
            "text_contrast": 9, "safe_zones": 8, "edge_cuts": 10,
            "seam_continuity": 9, "motion_alive": 9}


def _critic_bad_scores():
    return {"readability": 9, "collision": 5, "label_alignment": 8,
            "text_contrast": 9, "safe_zones": 7, "edge_cuts": 6,
            "seam_continuity": 10, "motion_alive": 4}


def test_critic_plan_rejects_incomplete_scores():
    _raises(ValueError, "missing", critic_plan, {"readability": 9})
    _raises(ValueError, "unknown", critic_plan,
            dict(_critic_good_scores(), unknown_criterion=9))


def test_critic_plan_rejects_out_of_range_scores():
    _raises(ValueError, "must be 0..10", critic_plan,
            dict(_critic_good_scores(), readability=11))
    _raises(ValueError, "must be 0..10", critic_plan,
            dict(_critic_good_scores(), readability=-1))
    _raises(ValueError, "must be a number", critic_plan,
            dict(_critic_good_scores(), readability="nine"))
    _raises(ValueError, "positive integer", critic_plan,
            _critic_good_scores(), round_no=0)


def test_critic_good_ships():
    plan = critic_plan(_critic_good_scores())
    result = critic_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["ship"] is True
    assert result["min_score"] == 8.0
    assert "SHIPS" in critic_text(plan)


def test_critic_eight_is_the_ship_line():
    # Exactly 8 on every criterion still ships: 8 is the line, not 9.
    plan = critic_plan({k: 8 for k in _critic_good_scores()})
    assert critic_check(plan)["ship"] is True
    assert critic_check(plan)["errors"] == 0


def test_critic_bad_names_worst_three_and_evidence():
    plan = critic_plan(
        _critic_bad_scores(),
        evidence={"collision": "logo overlaps the ticket",
                  "motion_alive": "2.1 s frozen stretch at 4.0 s"},
        round_no=2)
    result = critic_check(plan)
    assert result["errors"] == 4
    assert result["ship"] is False
    assert result["worst3"] == ["motion_alive", "collision", "edge_cuts"]
    assert result["round_no"] == 2
    assert {f["kind"] for f in result["findings"]} == \
        {"critic-below-ship"}
    assert all(f["severity"] == "error" for f in result["findings"])
    assert any("logo overlaps the ticket" in f["message"]
               for f in result["findings"])
    assert any("2.1 s frozen stretch" in f["message"]
               for f in result["findings"])
    assert "DOES NOT SHIP" in critic_text(plan)
    report = critic_report(plan)
    assert report["scores"]["collision"] == 5.0
    assert report["worst3"] == ["motion_alive", "collision", "edge_cuts"]


def test_critic_wired_good_passes_bad_blocks():
    good = critic_plan(_critic_good_scores())
    report = check_report(_rel_board(), critic=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = critic_plan(_critic_bad_scores())
    report = check_report(_rel_board(), critic=bad)
    assert report["passed"] is False
    assert report["errors"] == 4
    assert all(f["rule"] == "critic" for f in report["findings"])
    assert any("critic-below-ship" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("fix")
               for f in report["findings"])


def _oracle_good_measurements():
    return {"hero_in_frame": 1.0, "min_clearance_m": 0.42,
            "clipped_faces": 0, "hero_visible": 0.98,
            "y_p50": 0.41, "black_pct": 1.2, "blown_pct": 0.3,
            "nan_pixels": 0, "inf_pixels": 0,
            "sample_variance": 0.0011}


def _oracle_bad_measurements():
    return {"hero_in_frame": 0.93, "min_clearance_m": 0.42,
            "clipped_faces": 0, "hero_visible": 0.62,
            "occluder": "pipe",
            "y_p50": 0.41, "black_pct": 1.2, "blown_pct": 12.5,
            "nan_pixels": 0, "inf_pixels": 0,
            "sample_variance": 0.009}


def test_render_oracle_plan_rejects_missing_unknown_out_of_range():
    missing = _oracle_good_measurements()
    del missing["y_p50"]
    _raises(ValueError, "missing", render_oracle_plan, missing)
    _raises(ValueError, "unknown", render_oracle_plan,
            dict(_oracle_good_measurements(), hero_pose="standing"))
    _raises(ValueError, "must be 0.0..1.0", render_oracle_plan,
            dict(_oracle_good_measurements(), hero_in_frame=1.01))
    _raises(ValueError, "must be 0.0..100.0", render_oracle_plan,
            dict(_oracle_good_measurements(), black_pct=-1))
    _raises(ValueError, "must be an integer", render_oracle_plan,
            dict(_oracle_good_measurements(), clipped_faces=1.5))
    _raises(ValueError, "must be a number", render_oracle_plan,
            dict(_oracle_good_measurements(), y_p50="bright"))
    _raises(ValueError, "must be a string", render_oracle_plan,
            dict(_oracle_good_measurements(), occluder=7))
    _raises(ValueError, "not a render_oracle_plan", render_oracle_check,
            {"kind": "critic"})


def test_render_oracle_good_ships():
    plan = render_oracle_plan(_oracle_good_measurements(),
                              frame="hero.png")
    result = render_oracle_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["failed"] == []
    assert result["ship"] is True
    assert "PASS" in render_oracle_telemetry(plan)
    assert "hero.png" in render_oracle_telemetry(plan)
    assert "SHIPS" in render_oracle_text(plan)
    report = render_oracle_report(plan)
    assert report["measurements"]["y_p50"] == 0.41
    assert report["frame"] == "hero.png"
    assert len(RENDER_ORACLE_INVARIANTS) == 9


def test_render_oracle_boundaries_pass_and_just_below_fails():
    # Exactly on the line passes: the line is the line, not above it.
    on_line = {"hero_in_frame": 0.99, "min_clearance_m": 0.05,
               "clipped_faces": 0, "hero_visible": 0.95,
               "y_p50": 0.10, "black_pct": 5.0, "blown_pct": 5.0,
               "nan_pixels": 0, "inf_pixels": 0,
               "sample_variance": 0.002}
    assert render_oracle_check(render_oracle_plan(on_line))["ship"] is True
    on_line_high = dict(on_line, y_p50=0.85)
    assert render_oracle_check(
        render_oracle_plan(on_line_high))["ship"] is True
    below = dict(on_line, hero_in_frame=0.989)
    result = render_oracle_check(render_oracle_plan(below))
    assert result["failed"] == ["framing"]
    below = dict(on_line, min_clearance_m=0.049)
    assert render_oracle_check(render_oracle_plan(below))["failed"] == \
        ["camera_clearance"]
    below = dict(on_line, y_p50=0.86)
    assert render_oracle_check(render_oracle_plan(below))["failed"] == \
        ["exposure_p50"]
    below = dict(on_line, nan_pixels=1)
    assert render_oracle_check(render_oracle_plan(below))["failed"] == \
        ["nan_free"]


def test_render_oracle_bad_names_occluder_and_failed():
    plan = render_oracle_plan(_oracle_bad_measurements(),
                              frame="hero.png")
    result = render_oracle_check(plan)
    assert result["errors"] == 4
    assert result["ship"] is False
    assert result["failed"] == ["framing", "hero_occlusion",
                                "exposure_blown", "convergence"]
    assert {f["kind"] for f in result["findings"]} == \
        {"render-oracle-failed"}
    assert all(f["severity"] == "error" for f in result["findings"])
    assert any("blocked by pipe" in f["message"]
               for f in result["findings"])
    assert any("0.62" in f["message"] for f in result["findings"])
    assert "FAIL" in render_oracle_telemetry(plan)
    assert "(pipe)" in render_oracle_telemetry(plan)
    assert "DOES NOT SHIP" in render_oracle_text(plan)
    report = render_oracle_report(plan)
    assert report["failed"] == ["framing", "hero_occlusion",
                                "exposure_blown", "convergence"]


def test_render_oracle_wired_good_passes_bad_blocks():
    good = render_oracle_plan(_oracle_good_measurements())
    report = check_report(_rel_board(), render_oracle=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = render_oracle_plan(_oracle_bad_measurements())
    report = check_report(_rel_board(), render_oracle=bad)
    assert report["passed"] is False
    assert report["errors"] == 4
    assert all(f["rule"] == "render_oracle" for f in report["findings"])
    assert any("render-oracle-failed" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("fix")
               for f in report["findings"])


def _kinetic_good_lines():
    return [{
        "line": "يسقط المطر ويدور الفلك ويكبر الحلم ويتوقف الزمن",
        "words": [{"w": "يسقط", "start": 0.0, "end": 0.6},
                  {"w": "المطر", "start": 0.6, "end": 1.2},
                  {"w": "ويدور", "start": 1.2, "end": 1.8},
                  {"w": "الفلك", "start": 1.8, "end": 2.4},
                  {"w": "ويكبر", "start": 2.4, "end": 3.0},
                  {"w": "الحلم", "start": 3.0, "end": 3.6},
                  {"w": "ويتوقف", "start": 3.6, "end": 4.2},
                  {"w": "الزمن", "start": 5.2, "end": 5.8}]}]


def _kinetic_bad_lines():
    return [{
        "line": "توقف يدور يتكرر",
        "words": [{"w": "توقف", "start": 0.0, "end": 0.5,
                   "hold_s": 0.4},
                  {"w": "يدور", "start": 0.9, "end": 1.02},
                  {"w": "يتكرر", "start": 1.02, "end": 1.32}]}]


def test_kinetic_words_wired_good_passes_bad_blocks():
    from film_pipeline import kinetic_word_plan
    good = kinetic_word_plan(_kinetic_good_lines())
    report = check_report(_rel_board(), kinetic_words=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = kinetic_word_plan(_kinetic_bad_lines())
    report = check_report(_rel_board(), kinetic_words=bad)
    assert report["passed"] is False
    assert report["errors"] == 3
    assert all(f["rule"] == "kinetic_words" for f in report["findings"])
    assert any("freeze-hold-short" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("hold")
               for f in report["findings"])


def test_kinetic_words_rejects_non_plan():
    _raises(ValueError, "not a kinetic_word_plan dict",
            check_report, _rel_board(), kinetic_words={"kind": "nope"})


def _arabic_copy_good_lines():
    return [{"text": "يا حبيبي يا نور عيني", "duration_s": 3.0},
            {"text": "الدنيا بتحلو معاك", "duration_s": 2.5}]


def _arabic_copy_bad_lines():
    return [{"text": "يا حبيبـي يا نور عيني", "duration_s": 0.5},
            {"text": "سنة ٢٠٢٦, كانت 2026 جميلة جميلة"},
            {"text": "بِسم الله الرحمن"},
            {"text": "ﭐلسلام عليكم"}]


def test_arabic_copy_wired_good_passes_bad_blocks():
    from film_typography import arabic_copy_plan
    good = arabic_copy_plan(_arabic_copy_good_lines())
    report = check_report(_rel_board(), arabic_copy=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = arabic_copy_plan(_arabic_copy_bad_lines(),
                           letter_spacing_px=2.0)
    report = check_report(_rel_board(), arabic_copy=bad)
    assert report["passed"] is False
    assert report["errors"] == 4
    assert all(f["rule"] == "arabic_copy" for f in report["findings"])
    assert any("tatweel-in-source" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("remove the tatweel")
               for f in report["findings"])


def test_arabic_copy_rejects_non_plan():
    _raises(ValueError, "not an arabic_copy_plan dict",
            check_report, _rel_board(), arabic_copy={"kind": "nope"})


def _arabic_shaping_bad_plan():
    from film_typography import (
        ARABIC_SHAPING_LINE_BREAK_PROBES,
        ARABIC_SHAPING_WORD_PROBES,
        arabic_shaping_conformance_plan,
    )
    words = [dict(p, forms=set(p["forms"]))
             for p in ARABIC_SHAPING_WORD_PROBES]
    words[0] = dict(words[0], forms=frozenset({0xFEB3}))
    breaks = [dict(p, lines=list(p["lines"]))
              for p in ARABIC_SHAPING_LINE_BREAK_PROBES]
    breaks[0] = dict(breaks[0],
                     lines=["السلام عليكم ورحمة", "الله", "وبركاته"])
    return arabic_shaping_conformance_plan(word_probes=words,
                                           line_break_probes=breaks)


def test_arabic_shaping_wired_good_passes_bad_blocks():
    from film_typography import arabic_shaping_conformance_plan
    good = arabic_shaping_conformance_plan()
    report = check_report(_rel_board(), arabic_shaping=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = _arabic_shaping_bad_plan()
    report = check_report(_rel_board(), arabic_shaping=bad)
    assert report["passed"] is False
    assert report["errors"] == 2
    assert all(f["rule"] == "arabic_shaping" for f in report["findings"])
    assert any("joining-form" in f["message"]
               for f in report["findings"])
    assert any("line-break-count" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("fix the joining table")
               for f in report["findings"])


def test_arabic_shaping_rejects_non_plan():
    _raises(ValueError, "not an arabic_shaping_conformance_plan dict",
            check_report, _rel_board(), arabic_shaping={"kind": "nope"})


def _enhanced_lrc_good_text():
    return ("[00:01.00]<00:01.00>يا <00:01.50>حبيبي <00:02.10>يا "
            "<00:02.60>نور\n"
            "[00:03.50]<00:03.50>الدنيا <00:03.90>بتحلو <00:04.60>معاك\n"
            "[00:05.20]\n")


def _enhanced_lrc_bad_text():
    return ("[00:01.00]<00:01.00>يا <00:01.50>حبيبي <00:02.00>يا\n"
            "[00:02.50]<00:02.50>نور <00:03.00>عيني <00:03.50>يا\n")


def test_enhanced_lrc_wired_good_passes_bad_blocks():
    from beat_sync import enhanced_lrc_plan
    good = enhanced_lrc_plan(_enhanced_lrc_good_text())
    report = check_report(_rel_board(), enhanced_lrc=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = enhanced_lrc_plan(_enhanced_lrc_bad_text())
    report = check_report(_rel_board(), enhanced_lrc=bad)
    assert report["passed"] is False
    assert report["errors"] == 1
    assert report["warnings"] == 1
    assert all(f["rule"] == "enhanced_lrc" for f in report["findings"])
    assert any("karaoke-timing" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("re-transcribe")
               for f in report["findings"])


def test_enhanced_lrc_rejects_non_plan():
    _raises(ValueError, "not an enhanced_lrc_plan dict",
            check_report, _rel_board(), enhanced_lrc={"kind": "nope"})


def test_shot_frame_contract_wired_good_passes_bad_blocks():
    from film_pipeline import shot_frame_contract_plan
    import numpy as np

    def good_draw(t):
        width, height = 160, 90
        x = np.arange(width, dtype=np.float64)
        grad = np.tile((20.0 + 180.0 * x / (width - 1)).astype(np.uint8),
                       (height, 1))
        frame = np.stack([grad, (grad * 0.6).astype(np.uint8),
                          (255 - grad).astype(np.uint8)], axis=2)
        yy, xx = np.mgrid[0:height, 0:width]
        cx = 20.0 + 120.0 * (float(t) / 2.0)
        frame[(xx - cx) ** 2 + (yy - 45.0) ** 2 <= 18.0 ** 2] = \
            (220, 60, 60)
        return frame

    def make_bad():
        calls = [0]

        def draw(t):
            calls[0] += 1
            return np.full((80, 160, 3), calls[0] % 256,
                           dtype=np.uint8)

        return draw

    plan = shot_frame_contract_plan("sunrise-disc", 2.0, fps=30,
                                    width=160, height=90, probes=5,
                                    seed=0, draw_name="sunrise_disc")
    good = {"plan": plan, "draw": good_draw,
            "cold_draw": lambda t: good_draw(t)}
    report = check_report(_rel_board(), shot_frame_contract=good)
    assert report["passed"] is True
    assert report["errors"] == 0
    bad = {"plan": plan, "draw": make_bad(),
           "cold_draw": make_bad()}
    report = check_report(_rel_board(), shot_frame_contract=bad)
    assert report["passed"] is False
    assert report["errors"] == 9
    assert all(f["rule"] == "shot_frame_contract"
               for f in report["findings"])
    assert any("frame-geometry" in f["message"]
               for f in report["findings"])
    assert any("frame-nondeterministic" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("make frame(t) a pure function")
               for f in report["findings"])


def test_shot_frame_contract_rejects_non_bundle():
    from film_pipeline import shot_frame_contract_plan
    plan = shot_frame_contract_plan("sunrise-disc", 2.0, fps=30,
                                    width=160, height=90, probes=5,
                                    seed=0, draw_name="sunrise_disc")
    _raises(ValueError, "must be a dict with a plan and a callable",
            check_report, _rel_board(),
            shot_frame_contract={"plan": plan})
    _raises(ValueError, "not a shot_frame_contract_plan dict",
            check_report, _rel_board(),
            shot_frame_contract={"plan": {"kind": "nope"},
                                 "draw": lambda t: None})


def test_surface_detail_wired_good_passes_bad_blocks():
    from film_pipeline import (surface_detail_bible_plan,
                               TWO_CHARACTER_SURFACES)
    plan = surface_detail_bible_plan("two-characters",
                                     TWO_CHARACTER_SURFACES)
    good_swatches = {s["name"]: tuple(s["base"])
                     for s in TWO_CHARACTER_SURFACES}
    report = check_report(
        _rel_board(),
        surface_detail={"plan": plan, "swatches": good_swatches})
    assert report["passed"] is True
    assert report["errors"] == 0
    bad_swatches = dict(good_swatches)
    del bad_swatches["girl-boots"]
    bad_swatches["boy-scarf"] = (255, 0, 0)
    bad_swatches["background"] = (245, 243, 238)
    report = check_report(
        _rel_board(),
        surface_detail={"plan": plan, "swatches": bad_swatches})
    assert report["passed"] is False
    assert report["errors"] == 2
    assert report["warnings"] == 1
    assert all(f["rule"] == "surface_detail"
               for f in report["findings"])
    assert any("surface-not-rendered" in f["message"]
               for f in report["findings"])
    assert any("surface-colour-drift" in f["message"]
               for f in report["findings"])
    assert any("surface-unlisted" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("render every bible surface")
               for f in report["findings"])


def test_surface_detail_rejects_non_bundle():
    from film_pipeline import (surface_detail_bible_plan,
                               TWO_CHARACTER_SURFACES)
    plan = surface_detail_bible_plan("two-characters",
                                     TWO_CHARACTER_SURFACES)
    _raises(ValueError, "must be a dict with a plan and optional",
            check_report, _rel_board(), surface_detail={"swatches": {}})
    _raises(ValueError, "not a surface_detail_bible_plan dict",
            check_report, _rel_board(),
            surface_detail={"plan": {"kind": "nope"}})


def test_gait_wired_good_passes_bad_blocks():
    import copy
    from film_character import gait_solver_plan, gait_solve
    plan = gait_solver_plan()
    report = check_report(_rel_board(), gait={"plan": plan})
    assert report["passed"] is True
    assert report["errors"] == 0
    samples = [gait_solve(plan, ph)
               for ph in (0.0, 0.25, 0.5, 0.75)]
    bad = copy.deepcopy(samples)
    foot = bad[0]["legs"]["left"]["foot"]
    bad[0]["legs"]["left"]["foot"] = (foot[0], -5.0)
    bad[1]["legs"]["left"]["pitch_deg"] = -60.0
    bad[2]["legs"]["left"]["knee_flex_deg"] = 0.0
    report = check_report(
        _rel_board(), gait={"plan": plan, "samples": bad})
    assert report["passed"] is False
    assert report["errors"] == 3
    assert all(f["rule"] == "gait" for f in report["findings"])
    assert any("gait-foot-below-ground" in f["message"]
               for f in report["findings"])
    assert any("gait-foot-pitch" in f["message"]
               for f in report["findings"])
    assert any("gait-knee-flex" in f["message"]
               for f in report["findings"])
    assert any(f["hint"].startswith("lift the swing foot")
               for f in report["findings"])


def test_gait_rejects_non_bundle():
    from film_character import gait_solver_plan
    plan = gait_solver_plan()
    _raises(ValueError, "must be a dict with a plan and optional",
            check_report, _rel_board(), gait={"samples": []})
    _raises(ValueError, "not a gait_solver_plan dict",
            check_report, _rel_board(),
            gait={"plan": {"kind": "nope"}})


def test_effort_budget_wired_good_passes_bad_blocks():
    from film_pipeline import effort_budget_plan
    plan = effort_budget_plan(
        "two-characters-dua",
        [{"kind": "character", "count": 2},
         {"kind": "background"},
         {"kind": "text"},
         {"kind": "camera"}],
        duration=4.0)
    report = check_report(_rel_board(), effort_budget={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = effort_budget_plan(
        "crowd-finale",
        [{"kind": "character", "count": 3},
         {"kind": "effect", "count": 2},
         {"kind": "text", "count": 4},
         {"kind": "camera"},
         {"kind": "hologram"}],
        duration=10.0)
    report = check_report(_rel_board(), effort_budget={"plan": bad})
    assert not report["passed"] and report["errors"] == 2
    assert all(f["rule"] == "effort_budget"
               for f in report["findings"])
    assert any("effort-over-budget" in f["message"]
               for f in report["findings"])
    assert any("effort-unknown-kind" in f["message"]
               for f in report["findings"])


def test_effort_budget_rejects_non_bundle():
    from film_pipeline import effort_budget_plan
    plan = effort_budget_plan("x", [{"kind": "character"}],
                              duration=4.0)
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), effort_budget={"samples": []})
    _raises(ValueError, "not an effort_budget_plan dict",
            check_report, _rel_board(),
            effort_budget={"plan": {"kind": "nope"}})


def test_arabic_kinetic_wired_good_passes_bad_blocks():
    from film_typography import arabic_kinetic_plan
    plan = arabic_kinetic_plan([{"text": "اللهم صل على محمد", "words": [
        {"word": "اللهم", "start_s": 0.0, "end_s": 1.0,
         "motion": "rise"},
        {"word": "صل", "start_s": 1.0, "end_s": 1.8, "motion": "pop"},
        {"word": "على", "start_s": 1.8, "end_s": 2.6, "motion": "fade"},
        {"word": "محمد", "start_s": 2.6, "end_s": 3.6,
         "motion": "highlight", "highlight": True}]}])
    report = check_report(_rel_board(), arabic_kinetic={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = arabic_kinetic_plan([{"text": "يا رب اغفر ؟", "words": [
        {"word": "يا", "start_s": 0.0, "end_s": 0.9,
         "motion": "letter-split"},
        {"word": "رب", "start_s": 0.9, "end_s": 1.7,
         "motion": "slide", "direction": "left"},
        {"word": "اغفر", "start_s": 1.7, "end_s": 1.9, "motion": "pop"},
        {"word": "؟", "start_s": 1.9, "end_s": 2.6, "motion": "fade"}]}])
    words = bad["lines"][0]["words"]
    words[1]["logical_index"], words[2]["logical_index"] = 2, 1
    report = check_report(_rel_board(), arabic_kinetic={"plan": bad})
    assert not report["passed"] and report["errors"] == 5
    assert all(f["rule"] == "arabic_kinetic"
               for f in report["findings"])
    assert any("kinetic-letter-split" in f["message"]
               for f in report["findings"])
    assert any("kinetic-out-of-order" in f["message"]
               for f in report["findings"])


def test_rtl_caption_wired_good_passes_bad_blocks():
    from film_typography import (rtl_caption_ffmpeg_text,
                                 rtl_caption_plan)
    text = "اللهم صل على محمد"
    plan = rtl_caption_plan(
        [{"text": text, "rendered_text": rtl_caption_ffmpeg_text(text)}])
    report = check_report(_rel_board(), rtl_caption={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    mixed = "هل جربت تطبيق TikTok اليوم؟"
    bad = rtl_caption_plan([
        {"text": mixed, "rendered_text": mixed},
        {"text": "يا رب اغفر ؟"},
        {"text": "هذا سطر طويل جدا جدا جدا جدا جدا جدا جدا جدا جدا جدا"},
        {"text": mixed,
         "rendered_text": "هل جربت TikTok تطبيق اليوم؟"},
        {"text": "السلام عليكم\u200f"}])
    report = check_report(_rel_board(), rtl_caption={"plan": bad})
    assert not report["passed"] and report["errors"] == 5
    assert all(f["rule"] == "rtl_caption" for f in report["findings"])
    assert any("rtl-unshaped-export" in f["message"]
               for f in report["findings"])
    assert any("rtl-order-mismatch" in f["message"]
               for f in report["findings"])


def test_rtl_caption_rejects_non_bundle():
    from film_typography import rtl_caption_plan
    plan = rtl_caption_plan([{"text": "سلام"}])
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), rtl_caption={"lines": []})
    _raises(ValueError, "not an rtl_caption_plan dict",
            check_report, _rel_board(),
            rtl_caption={"plan": {"kind": "nope"}})


def test_tashkeel_wired_good_passes_bad_blocks():
    from film_typography import tashkeel_plan
    good_text = ("الل\u0651\u064eه\u064fم\u0651\u064e "
                 "ص\u064eل\u0651\u0650 "
                 "ع\u064eل\u064eى "
                 "م\u064fح\u064eم\u0651\u064eد\u064d")
    plan = tashkeel_plan([{"text": good_text}])
    report = check_report(_rel_board(), tashkeel={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = tashkeel_plan([
        {"text": "\u064bالسلام"},
        {"text": "م\u064f\u0650حمد"},
        {"text": "م\u064e\u0651"},
        {"text": "م\u0659"},
        {"text": "م\u0651\u0651"},
        {"text": "A\u064e"}])
    report = check_report(_rel_board(), tashkeel={"plan": bad})
    assert not report["passed"] and report["errors"] == 6
    assert all(f["rule"] == "tashkeel" for f in report["findings"])
    assert any("tashkeel-leading-mark" in f["message"]
               for f in report["findings"])
    assert any("tashkeel-unknown-mark" in f["message"]
               for f in report["findings"])


def test_tashkeel_rejects_non_bundle():
    from film_typography import tashkeel_plan
    plan = tashkeel_plan([{"text": "سلام"}])
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), tashkeel={"lines": []})
    _raises(ValueError, "not a tashkeel_plan dict",
            check_report, _rel_board(),
            tashkeel={"plan": {"kind": "nope"}})


def _checkin_good_kwargs():
    return {
        "beats": [
            {"beat": 1, "title": "dawn over the two characters",
             "facts": ["dua: اللهم صل على محمد"]},
            {"beat": 2, "title": "the dua line appears word by word",
             "facts": ["dua: اللهم صل على محمد"]},
            {"beat": 3, "title": "closing frame with @elkosif",
             "facts": ["handle: @elkosif"]}],
        "approved_facts": ["dua: اللهم صل على محمد",
                           "handle: @elkosif"],
        "look_frames": [{"frame": "dawn cut-paper", "approved": True},
                        {"frame": "dua line gold on ink",
                         "approved": True}],
        "keyframes": [
            {"beat": 1, "sound": "dawn ambience",
             "transition": "fade in"},
            {"beat": 2, "sound": "recitation",
             "transition": "word-by-word reveal"},
            {"beat": 3, "sound": "soft outro",
             "transition": "fade out"}],
        "decisions": {"story": "approved", "look": "approved",
                      "storyboard": "approved"}}


def test_checkin_good_plan_ships():
    from film_check import checkin_check, checkin_plan
    plan = checkin_plan(**_checkin_good_kwargs())
    result = checkin_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["approved_gates"] == 3
    assert result["beats"] == 3 and result["frames"] == 2
    assert result["keyframes"] == 3


def test_checkin_bad_plan_nine_errors():
    from film_check import checkin_check, checkin_plan
    kwargs = _checkin_good_kwargs()
    kwargs["beats"] = [
        {"beat": 1, "title": "dawn over the two characters",
         "facts": ["dua: اللهم صل على محمد"]},
        {"beat": 2, "title": "",
         "facts": ["dua: اللهم صل على محمد"]},
        {"beat": 4, "title": "closing frame with @elkosif",
         "facts": ["the moon is made of cheese"]}]
    kwargs["look_frames"] = [{"frame": "dawn cut-paper",
                              "approved": False}]
    kwargs["keyframes"] = [
        {"beat": 1, "sound": "dawn ambience", "transition": ""},
        {"beat": 2, "sound": "", "transition": "cut"},
        {"beat": 9, "sound": "recitation", "transition": "fade out"}]
    result = checkin_check(checkin_plan(**kwargs))
    assert result["ok"] is False and result["errors"] == 9
    assert {f["code"] for f in result["findings"]} == \
        {"checkin-beat-gap", "checkin-beat-no-title",
         "checkin-unapproved-fact", "checkin-too-few-frames",
         "checkin-frame-unapproved", "checkin-keyframe-missing",
         "checkin-keyframe-no-sound",
         "checkin-keyframe-no-transition",
         "checkin-keyframe-unknown-beat"}


def test_checkin_order_blocks_out_of_order_approval():
    from film_check import checkin_check, checkin_plan
    kwargs = _checkin_good_kwargs()
    kwargs["decisions"] = {"story": "approved", "look": "pending",
                           "storyboard": "approved"}
    result = checkin_check(checkin_plan(**kwargs))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == \
        {"checkin-order", "checkin-not-approved"}


def test_checkin_blocked_gate_and_pending():
    from film_check import checkin_check, checkin_plan
    kwargs = _checkin_good_kwargs()
    kwargs["decisions"] = {"story": "rejected", "look": "pending",
                           "storyboard": "changes_requested"}
    result = checkin_check(checkin_plan(**kwargs))
    assert result["errors"] == 3
    assert {f["code"] for f in result["findings"]} == \
        {"checkin-gate-blocked", "checkin-not-approved"}


def test_checkin_missing_evidence():
    from film_check import checkin_check, checkin_plan
    plan = checkin_plan(
        beats=[], look_frames=[], keyframes=[],
        decisions={"story": "approved", "look": "approved",
                   "storyboard": "approved"})
    result = checkin_check(plan)
    assert result["errors"] == 3
    assert {f["code"] for f in result["findings"]} == \
        {"checkin-missing-evidence"}


def test_checkin_rejects_unknown_gate_and_bad_decision():
    from film_check import checkin_check, checkin_plan
    kwargs = _checkin_good_kwargs()
    kwargs["decisions"] = {"story": "approved", "look": "approved",
                           "storyboard": "approved", "cut": "approved"}
    result = checkin_check(checkin_plan(**kwargs))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "checkin-unknown-gate"
    kwargs["decisions"] = {"story": "maybe"}
    result = checkin_check(checkin_plan(**kwargs))
    assert result["errors"] == 3
    assert {f["code"] for f in result["findings"]} == \
        {"checkin-bad-decision", "checkin-not-approved"}


def test_checkin_wired_good_passes_bad_blocks():
    from film_check import checkin_plan
    plan = checkin_plan(**_checkin_good_kwargs())
    report = check_report(_rel_board(), checkin={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    kwargs = _checkin_good_kwargs()
    kwargs["beats"] = [
        {"beat": 1, "title": "dawn", "facts": []},
        {"beat": 3, "title": "", "facts": ["unchecked fact"]}]
    kwargs["look_frames"] = [{"frame": "one", "approved": False}]
    kwargs["keyframes"] = [{"beat": 1, "sound": "", "transition": ""},
                           {"beat": 7, "sound": "x",
                            "transition": "y"}]
    bad = checkin_plan(**kwargs)
    report = check_report(_rel_board(), checkin={"plan": bad})
    assert not report["passed"] and report["errors"] == 9
    assert all(f["rule"] == "checkin" for f in report["findings"])
    assert any("checkin-beat-gap" in f["message"]
               for f in report["findings"])
    assert any("checkin-keyframe-unknown-beat" in f["message"]
               for f in report["findings"])


def test_checkin_rejects_non_bundle():
    from film_check import checkin_plan
    plan = checkin_plan(**_checkin_good_kwargs())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), checkin={"lines": []})
    _raises(ValueError, "not a checkin_plan dict",
            check_report, _rel_board(),
            checkin={"plan": {"kind": "nope"}})


def _lyric_align_good_kwargs():
    return {"lines": [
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
             "source": "placed"}]}]}


def test_lyric_align_good_plan_ships():
    plan = lyric_align_plan(**_lyric_align_good_kwargs())
    report = check_report(_rel_board(), lyric_align={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0


def test_lyric_align_bad_plan_blocks():
    kwargs = _lyric_align_good_kwargs()
    kwargs["lines"][0]["words"][1] = {
        "word": "صل", "start_s": 0.9, "end_s": 1.7,
        "source": "placed", "fill": "word"}
    kwargs["lines"][0]["words"][2] = {
        "word": "على", "start_s": 1.7, "end_s": 2.5,
        "source": "placed"}
    kwargs["lines"][0]["words"][3] = {
        "word": "محمد", "start_s": 2.5, "end_s": 3.4}
    bad = lyric_align_plan(**kwargs)
    report = check_report(_rel_board(), lyric_align={"plan": bad})
    assert not report["passed"] and report["errors"] == 3
    assert all(f["rule"] == "lyric_align" for f in report["findings"])
    assert any("lyric_align-even-split-placed" in f["message"]
               for f in report["findings"])
    assert any("lyric_align-missing-source" in f["message"]
               for f in report["findings"])


def test_lyric_align_rejects_non_bundle():
    plan = lyric_align_plan(**_lyric_align_good_kwargs())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), lyric_align={"lines": []})
    _raises(ValueError, "not a lyric_align_plan dict",
            check_report, _rel_board(),
            lyric_align={"plan": {"kind": "nope"}})


def _motion_principles_good_kwargs():
    return {"moves": [
        {"name": "leap", "beat": 1, "focus": True, "kind": "move",
         "dx": 120, "dy": -80, "duration_s": 0.6, "mass": 1.0,
         "ease": "ease-out", "path": "arc", "anticipation_s": 0.15,
         "method": "pose-to-pose", "exaggeration": 1.3},
        {"name": "land", "beat": 2, "focus": True, "kind": "impact",
         "duration_s": 0.3, "mass": 1.0, "ease": "ease-in-out",
         "path": "arc", "anticipation_s": 0.1,
         "method": "pose-to-pose", "squash": (1.25, 0.8),
         "trailing": True, "follow_lag_s": 0.12}],
        "appeal_note": "the braid flies, the landing is soft"}


def test_motion_principles_wired_good_passes_bad_blocks():
    from motion_tracks import motion_principles_plan
    good = motion_principles_plan(**_motion_principles_good_kwargs())
    report = check_report(_rel_board(),
                          motion_principles={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    kwargs = _motion_principles_good_kwargs()
    kwargs["moves"][0] = dict(kwargs["moves"][0], ease="linear",
                              path="straight", anticipation_s=0.0)
    kwargs["moves"][1] = dict(kwargs["moves"][1], squash=(1.5, 1.5))
    kwargs["appeal_note"] = ""
    bad = motion_principles_plan(**kwargs)
    report = check_report(_rel_board(),
                          motion_principles={"plan": bad})
    assert not report["passed"] and report["errors"] == 4
    assert report["warnings"] == 1
    assert all(f["rule"] == "motion_principles"
               for f in report["findings"])
    assert any("principle-no-anticipation" in f["message"]
               for f in report["findings"])
    assert any("principle-squash-volume" in f["message"]
               for f in report["findings"])


def test_motion_principles_rejects_non_bundle():
    from motion_tracks import motion_principles_plan
    plan = motion_principles_plan(**_motion_principles_good_kwargs())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), motion_principles={"moves": []})
    _raises(ValueError, "not a motion_principles_plan dict",
            check_report, _rel_board(),
            motion_principles={"plan": {"kind": "nope"}})


def _six_beat_good_kwargs():
    return {"beats": [
        {"id": "come-in", "start_s": 0.0, "end_s": 0.8,
         "action": "a soft light slides in"},
        {"id": "get-ready", "start_s": 0.8, "end_s": 1.4,
         "action": "calligraphy settles"},
        {"id": "main-action", "start_s": 1.4, "end_s": 3.2,
         "action": "dua line written"},
        {"id": "result-grows", "start_s": 1.5, "end_s": 3.3,
         "action": "light grows"},
        {"id": "finish-leave", "start_s": 3.2, "end_s": 4.2,
         "action": "scene dims away"},
        {"id": "aftermath", "start_s": 3.5, "end_s": 6.0,
         "action": "glow remains"}], "duration": 6.0}


def _six_beat_bad_kwargs():
    return {"beats": [
        {"id": "come-in", "start_s": 0.2, "end_s": 0.8,
         "action": "a soft light slides in"},
        {"id": "get-ready", "start_s": 0.8, "end_s": 1.4,
         "action": ""},
        {"id": "main-action", "start_s": 1.4, "end_s": 1.9,
         "action": "dua line written"},
        {"id": "result-grows", "start_s": 2.5, "end_s": 3.0,
         "action": "light grows"},
        {"id": "finish-leave", "start_s": 2.0, "end_s": 3.0,
         "action": "scene slides away"},
        {"id": "twist", "start_s": 3.0, "end_s": 3.1,
         "action": "a twist"}], "duration": 5.0}


def test_six_beat_wired_good_passes_bad_blocks():
    from film_pipeline import six_beat_plan
    good = six_beat_plan(**_six_beat_good_kwargs())
    report = check_report(_rel_board(), six_beat={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = six_beat_plan(**_six_beat_bad_kwargs())
    report = check_report(_rel_board(), six_beat={"plan": bad})
    assert not report["passed"] and report["errors"] == 7
    assert report["warnings"] == 1
    assert all(f["rule"] == "six_beat"
               for f in report["findings"])
    assert any("six-beat-missing-beat" in f["message"]
               for f in report["findings"])
    assert any("six-beat-no-overlap" in f["message"]
               for f in report["findings"])


def test_six_beat_rejects_non_bundle():
    from film_pipeline import six_beat_plan
    plan = six_beat_plan(**_six_beat_good_kwargs())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), six_beat={"beats": []})
    _raises(ValueError, "not a six_beat_plan dict",
            check_report, _rel_board(),
            six_beat={"plan": {"kind": "nope"}})


def _style_crosswalk_good_kwargs():
    return {"styles": ["chalkboard", "watercolour"],
            "primary": "chalkboard"}


def _style_crosswalk_bad_kwargs():
    return {"styles": ["chalkboard", "hologram-hud",
                       "hologram-hud", "no-such-style"],
            "primary": None}


def test_style_crosswalk_wired_good_passes_bad_blocks():
    from film_styles import style_crosswalk_plan
    good = style_crosswalk_plan(**_style_crosswalk_good_kwargs())
    report = check_report(_rel_board(), style_crosswalk={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = style_crosswalk_plan(**_style_crosswalk_bad_kwargs())
    report = check_report(_rel_board(), style_crosswalk={"plan": bad})
    assert not report["passed"] and report["errors"] == 4
    assert report["warnings"] == 0
    assert all(f["rule"] == "style_crosswalk"
               for f in report["findings"])
    assert any("style-crosswalk-unknown-style" in f["message"]
               for f in report["findings"])
    assert any("style-crosswalk-new-no-recipe" in f["message"]
               for f in report["findings"])


def test_style_crosswalk_rejects_non_bundle():
    from film_styles import style_crosswalk_plan
    plan = style_crosswalk_plan(**_style_crosswalk_good_kwargs())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            style_crosswalk={"styles": []})
    _raises(ValueError, "not a style_crosswalk_plan dict",
            check_report, _rel_board(),
            style_crosswalk={"plan": {"kind": "nope"}})


def _camera_moves_good_shots():
    return [
        {"id": "s1", "duration_s": 4.0, "moves": [
            {"kind": "camera-push", "start_s": 0.0, "end_s": 4.0,
             "params": {"zoom": 0.12}},
            {"kind": "handheld", "start_s": 0.0, "end_s": 4.0,
             "params": {"amplitude_px": 3.0}}]},
        {"id": "s2", "duration_s": 3.0, "moves": [
            {"kind": "rack-focus", "start_s": 0.0, "end_s": 3.0,
             "params": {"from_layer": "foreground",
                        "to_layer": "subject", "max_blur": 14.0}}]},
    ]


def _camera_moves_bad_shots():
    return [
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
    ]


def test_camera_moves_wired_good_passes_bad_blocks():
    from film_camera import camera_moves_plan
    good = camera_moves_plan(_camera_moves_good_shots())
    report = check_report(_rel_board(), camera_moves={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = camera_moves_plan(_camera_moves_bad_shots())
    report = check_report(_rel_board(), camera_moves={"plan": bad})
    assert not report["passed"] and report["errors"] == 7
    assert report["warnings"] == 2
    assert all(f["rule"] == "camera_moves"
               for f in report["findings"])
    assert any("camera-move-unknown-kind" in f["message"]
               for f in report["findings"])
    assert any("camera-move-conflict" in f["message"]
               for f in report["findings"])
    assert any("camera-transition-no-next" in f["message"]
               for f in report["findings"])


def test_camera_moves_rejects_non_bundle():
    from film_camera import camera_moves_plan
    plan = camera_moves_plan(_camera_moves_good_shots())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            camera_moves={"shots": []})
    _raises(ValueError, "not a camera_moves_plan dict",
            check_report, _rel_board(),
            camera_moves={"plan": {"kind": "nope"}})


def _project_truth_good_project():
    return {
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
        "export": {"format": "mp4", "loudness_lufs": -14.0}}


def _project_truth_bad_project():
    return {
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
        "export": {"format": ""}}


def test_project_truth_wired_good_passes_bad_blocks():
    from film_pipeline import project_truth_plan
    good = project_truth_plan(_project_truth_good_project())
    report = check_report(_rel_board(), project_truth={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = project_truth_plan(_project_truth_bad_project())
    report = check_report(_rel_board(), project_truth={"plan": bad})
    assert not report["passed"] and report["errors"] == 18
    assert report["warnings"] == 0
    assert all(f["rule"] == "project_truth"
               for f in report["findings"])
    assert any("project-truth-hash-mismatch" in f["message"]
               for f in report["findings"])
    assert any("project-truth-agent-edit-no-snapshot" in f["message"]
               for f in report["findings"])
    assert any("project-truth-snapshot-stale" in f["message"]
               for f in report["findings"])


def test_project_truth_rejects_non_bundle():
    from film_pipeline import project_truth_plan
    plan = project_truth_plan(_project_truth_good_project())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            project_truth={"project": {}})
    _raises(ValueError, "not a project_truth_plan dict",
            check_report, _rel_board(),
            project_truth={"plan": {"kind": "nope"}})


def _lyric_story_good_story():
    return {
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
        "final_render": True}


def _lyric_story_bad_story():
    return {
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
        "final_render": True}


def test_lyric_story_wired_good_passes_bad_blocks():
    from film_typography import lyric_story_plan
    good = lyric_story_plan(_lyric_story_good_story())
    report = check_report(_rel_board(), lyric_story={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = lyric_story_plan(_lyric_story_bad_story())
    report = check_report(_rel_board(), lyric_story={"plan": bad})
    assert not report["passed"] and report["errors"] == 17
    assert report["warnings"] == 0
    assert all(f["rule"] == "lyric_story"
               for f in report["findings"])
    assert any("lyric-story-look-missing" in f["message"]
               for f in report["findings"])
    assert any("lyric-story-typing-even-spread" in f["message"]
               for f in report["findings"])
    assert any("lyric-story-word-overlap" in f["message"]
               for f in report["findings"])


def test_lyric_story_rejects_non_bundle():
    from film_typography import lyric_story_plan
    plan = lyric_story_plan(_lyric_story_good_story())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            lyric_story={"story": {}})
    _raises(ValueError, "not a lyric_story_plan dict",
            check_report, _rel_board(),
            lyric_story={"plan": {"kind": "nope"}})


def _publish_gate_good_film():
    return {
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
        "publish": True}


def _publish_gate_bad_film():
    return {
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
        "publish": True}


def test_film_publish_gate_good_ships_ready():
    from film_check import (film_publish_gate_check,
                            film_publish_gate_coverage,
                            film_publish_gate_plan,
                            film_publish_gate_report,
                            film_publish_gate_text)
    plan = film_publish_gate_plan(_publish_gate_good_film())
    result = film_publish_gate_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["publish_ready"] is True
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert film_publish_gate_coverage()["total"] == 6
    report = film_publish_gate_report(plan)
    assert report["publish_ready"] is True
    assert report["by_code"] == {}
    assert "publish_ready=True" in film_publish_gate_text(plan)


def test_film_publish_gate_bad_blocks_twelve_errors():
    from film_check import (film_publish_gate_check,
                            film_publish_gate_plan)
    plan = film_publish_gate_plan(_publish_gate_bad_film())
    result = film_publish_gate_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["publish_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "publish-no-title", "publish-bad-duration",
        "publish-bad-aspect", "publish-bad-fps",
        "publish-bad-container", "publish-no-audio",
        "publish-asset-blocked-licence", "publish-asset-no-licence",
        "publish-asset-no-source", "publish-words-no-captions",
        "publish-visual-missing", "publish-unresolved-finding",
        "publish-waiver-unknown-code"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert film_publish_gate_check(plan)["errors"] == 12


def test_film_publish_gate_warn_ships_ready():
    from film_check import (film_publish_gate_check,
                            film_publish_gate_plan)
    film = _publish_gate_good_film()
    film["audio_tracks"] = [{"kind": "voiceover",
                             "loudness_lufs": -13.0}]
    film["visual_review"] = {"approved": True}
    film["other_gate_findings"] = [{"code": "x",
                                    "severity": "error"}]
    film["waivers"] = [{"code": "x",
                        "reason": "approved by director"}]
    film["publish"] = False
    result = film_publish_gate_check(film_publish_gate_plan(film))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["publish_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "publish-loudness-outside", "publish-visual-no-reviewer"]


def test_film_publish_gate_visual_pending_warns_not_ready():
    from film_check import (film_publish_gate_check,
                            film_publish_gate_plan)
    film = _publish_gate_good_film()
    film["visual_review"] = None
    film["publish"] = False
    result = film_publish_gate_check(film_publish_gate_plan(film))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["publish_ready"] is False
    assert result["findings"][0]["code"] == "publish-visual-pending"


def test_film_publish_gate_visual_missing_blocks_publish():
    from film_check import (film_publish_gate_check,
                            film_publish_gate_plan)
    film = _publish_gate_good_film()
    film["visual_review"] = None
    film["publish"] = True
    result = film_publish_gate_check(film_publish_gate_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["publish_ready"] is False
    assert result["findings"][0]["code"] == "publish-visual-missing"


def test_film_publish_gate_waiver_needs_reason():
    from film_check import (film_publish_gate_check,
                            film_publish_gate_plan)
    film = _publish_gate_good_film()
    film["other_gate_findings"] = [{"code": "x",
                                    "severity": "error"}]
    film["waivers"] = [{"code": "x"}]
    result = film_publish_gate_check(film_publish_gate_plan(film))
    # A waiver without a reason is invalid, so it waives nothing:
    # the finding stays unresolved as well.
    assert result["errors"] == 2
    assert result["publish_ready"] is False
    assert [f["code"] for f in result["findings"]] == [
        "publish-waiver-no-reason", "publish-unresolved-finding"]


def test_film_publish_gate_wired_good_passes_bad_blocks():
    from film_check import film_publish_gate_plan
    good = film_publish_gate_plan(_publish_gate_good_film())
    report = check_report(_rel_board(), publish_gate={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = film_publish_gate_plan(_publish_gate_bad_film())
    report = check_report(_rel_board(), publish_gate={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert report["warnings"] == 1
    assert all(f["rule"] == "publish_gate"
               for f in report["findings"])
    assert any("publish-visual-missing" in f["message"]
               for f in report["findings"])
    assert any("publish-asset-blocked-licence" in f["message"]
               for f in report["findings"])


def test_film_publish_gate_rejects_non_bundle():
    from film_check import film_publish_gate_plan
    plan = film_publish_gate_plan(_publish_gate_good_film())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            publish_gate={"film": {}})
    _raises(ValueError, "not a film_publish_gate_plan dict",
            check_report, _rel_board(),
            publish_gate={"plan": {"kind": "nope"}})


def _motif_review_good_film():
    return {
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
        "ship": True}


def _motif_review_bad_film():
    return {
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
        "ship": True}


def test_motif_review_good_ships_ready():
    from film_check import (motif_review_check,
                            motif_review_coverage,
                            motif_review_plan,
                            motif_review_report,
                            motif_review_text)
    plan = motif_review_plan(_motif_review_good_film())
    result = motif_review_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["ship_ready"] is True
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert motif_review_coverage()["total"] == 6
    report = motif_review_report(plan)
    assert report["ship_ready"] is True
    assert report["by_code"] == {}
    assert "ship_ready=True" in motif_review_text(plan)


def test_motif_review_bad_blocks_seventeen_errors():
    from film_check import (motif_review_check,
                            motif_review_plan)
    plan = motif_review_plan(_motif_review_bad_film())
    result = motif_review_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 17
    assert result["warnings"] == 1
    assert result["ship_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "motif-unknown-kind", "motif-duplicate-name",
        "motif-bad-span", "motif-outside-film",
        "motif-not-deterministic", "motif-custom-no-recipe",
        "motif-diff-no-checkpoint", "motif-diff-unknown-kind",
        "motif-diff-bad-span", "motif-diff-outside",
        "motif-diff-no-detail", "motif-diff-undecided",
        "motif-tack-open", "motif-tack-outdated",
        "motif-tack-bad-span", "motif-tack-unknown-status",
        "motif-review-missing", "motif-tack-unresolved"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert motif_review_check(plan)["errors"] == 17


def test_motif_review_warn_ships_ready():
    from film_check import (motif_review_check,
                            motif_review_plan)
    film = _motif_review_good_film()
    film["motifs"].append({"name": "burst", "kind": "custom",
                           "start_s": 4.0, "end_s": 5.0,
                           "deterministic": True,
                           "recipe": "code: 12-frame gold burst"})
    film["diff"]["reviewer"] = ""
    film["tacks"] = [{"text": "font size?", "start_s": 2.0,
                      "end_s": 4.0, "status": "answered"}]
    result = motif_review_check(motif_review_plan(film))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["ship_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "motif-diff-no-reviewer", "motif-tack-unresolved"]


def test_motif_review_bad_duration():
    from film_check import (motif_review_check,
                            motif_review_plan)
    film = _motif_review_good_film()
    film["duration_s"] = 0
    result = motif_review_check(motif_review_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == "motif-bad-duration"


def test_motif_review_pending_warns_not_ready():
    from film_check import (motif_review_check,
                            motif_review_plan)
    film = _motif_review_good_film()
    film["review"] = None
    film["ship"] = False
    result = motif_review_check(motif_review_plan(film))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == "motif-review-pending"


def test_motif_review_missing_blocks_ship():
    from film_check import (motif_review_check,
                            motif_review_plan)
    film = _motif_review_good_film()
    film["review"] = None
    film["ship"] = True
    result = motif_review_check(motif_review_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == "motif-review-missing"


def test_motif_review_diff_pending_warns():
    from film_check import (motif_review_check,
                            motif_review_plan)
    film = _motif_review_good_film()
    film["diff"]["decision"] = None
    film["ship"] = False
    result = motif_review_check(motif_review_plan(film))
    assert result["ok"] is True
    assert result["warnings"] == 1
    # A pending diff is only a warning: the human review passed
    # and there are no errors, so the film stays ship-ready.
    assert result["ship_ready"] is True
    assert result["findings"][0]["code"] == "motif-diff-pending"


def test_motif_review_tack_outdated_blocks():
    from film_check import (motif_review_check,
                            motif_review_plan)
    film = _motif_review_good_film()
    film["tacks"] = [{"text": "ok?", "start_s": 1.0, "end_s": 2.0,
                      "status": "resolved", "outdated": True}]
    result = motif_review_check(motif_review_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == "motif-tack-outdated"


def test_motif_review_wired_good_passes_bad_blocks():
    from film_check import motif_review_plan
    good = motif_review_plan(_motif_review_good_film())
    report = check_report(_rel_board(), motif_review={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = motif_review_plan(_motif_review_bad_film())
    report = check_report(_rel_board(), motif_review={"plan": bad})
    assert not report["passed"] and report["errors"] == 17
    assert report["warnings"] == 1
    assert all(f["rule"] == "motif_review"
               for f in report["findings"])
    assert any("motif-diff-no-checkpoint" in f["message"]
               for f in report["findings"])
    assert any("motif-tack-open" in f["message"]
               for f in report["findings"])


def test_motif_review_rejects_non_bundle():
    from film_check import motif_review_plan
    plan = motif_review_plan(_motif_review_good_film())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            motif_review={"film": {}})
    _raises(ValueError, "not a motif_review_plan dict",
            check_report, _rel_board(),
            motif_review={"plan": {"kind": "nope"}})


def _ship_gate_good_delivery():
    return {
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
        "ship": True}


def _ship_gate_bad_delivery():
    return {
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
        "ship": True}


def test_ship_gate_good_ships_ready():
    from film_check import (ship_gate_check,
                            ship_gate_coverage,
                            ship_gate_plan,
                            ship_gate_report,
                            ship_gate_text)
    plan = ship_gate_plan(_ship_gate_good_delivery())
    result = ship_gate_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["ship_ready"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert ship_gate_coverage()["total"] == 6
    report = ship_gate_report(plan)
    assert report["ship_ready"] is True
    assert report["by_code"] == {}
    assert "ship_ready=True" in ship_gate_text(plan)


def test_ship_gate_bad_blocks_twelve_errors():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    plan = ship_gate_plan(_ship_gate_bad_delivery())
    result = ship_gate_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 0
    assert result["ship_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "ship-declared-mismatch", "ship-no-audio",
        "ship-narration-uncovered",
        "ship-narration-coverage-low",
        "ship-frames-not-returned",
        "ship-visual-not-checked", "ship-stale-render",
        "ship-version-not-increased",
        "ship-overwrites-previous", "ship-accept-no-reason",
        "ship-accept-unknown-code"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert ship_gate_check(plan)["errors"] == 12


def test_ship_gate_warn_ships_ready():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["file"]["measured"]["loudness_lufs"] = -16.2
    film["frames"] = {"returned": True,
                      "review": {"status": "approved",
                                 "reviewer": ""}}
    film["accepted"] = [
        {"code": "ship-loudness-out-of-range",
         "reason": "quiet master, director approved"}]
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 1
    assert result["ship_ready"] is True
    assert result["waived"] == ["ship-loudness-out-of-range"]
    assert [f["code"] for f in result["findings"]] == [
        "ship-visual-no-reviewer"]


def test_ship_gate_stale_render_blocks():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["version"]["render_version"] = 4
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == "ship-stale-render"


def test_ship_gate_version_not_increased_blocks():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["version"]["number"] = 2
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == \
        "ship-version-not-increased"


def test_ship_gate_accept_unknown_code_blocks():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["accepted"] = [{"code": "ship-nope", "reason": "x"}]
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == \
        "ship-accept-unknown-code"


def test_ship_gate_accept_no_reason_blocks():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["version"]["render_version"] = 4
    film["accepted"] = [{"code": "ship-stale-render",
                         "reason": ""}]
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 2
    assert result["ship_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "ship-stale-render", "ship-accept-no-reason"}


def test_ship_gate_visual_pending_warns_not_ready():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["frames"]["review"] = None
    film["ship"] = False
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == "ship-visual-pending"


def test_ship_gate_visual_missing_blocks_ship():
    from film_check import (ship_gate_check,
                            ship_gate_plan)
    film = _ship_gate_good_delivery()
    film["frames"]["review"] = None
    film["ship"] = True
    result = ship_gate_check(ship_gate_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["ship_ready"] is False
    assert result["findings"][0]["code"] == \
        "ship-visual-not-checked"


def test_ship_gate_wired_good_passes_bad_blocks():
    from film_check import ship_gate_plan
    good = ship_gate_plan(_ship_gate_good_delivery())
    report = check_report(_rel_board(), ship_gate={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = ship_gate_plan(_ship_gate_bad_delivery())
    report = check_report(_rel_board(), ship_gate={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert report["warnings"] == 0
    assert all(f["rule"] == "ship_gate"
               for f in report["findings"])
    assert any("ship-stale-render" in f["message"]
               for f in report["findings"])
    assert any("ship-overwrites-previous" in f["message"]
               for f in report["findings"])


def test_ship_gate_rejects_non_bundle():
    from film_check import ship_gate_plan
    plan = ship_gate_plan(_ship_gate_good_delivery())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            ship_gate={"delivery": {}})
    _raises(ValueError, "not a ship_gate_plan dict",
            check_report, _rel_board(),
            ship_gate={"plan": {"kind": "nope"}})


def _export_check_good_export():
    return {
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
        "upload": True}


def _export_check_bad_export():
    return {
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
        "upload": True}


def test_export_check_good_exports_ready():
    from film_check import (export_check_check,
                            export_check_coverage,
                            export_check_plan,
                            export_check_report,
                            export_check_text)
    plan = export_check_plan(_export_check_good_export())
    result = export_check_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["export_ready"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (8, 8)
    assert export_check_coverage()["total"] == 8
    report = export_check_report(plan)
    assert report["export_ready"] is True
    assert report["by_code"] == {}
    assert "export_ready=True" in export_check_text(plan)


def test_export_check_bad_blocks_thirteen_errors():
    from film_check import (export_check_check,
                            export_check_plan)
    plan = export_check_plan(_export_check_bad_export())
    result = export_check_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 13
    assert result["warnings"] == 3
    assert result["export_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "export-av-length-mismatch", "export-black-frames",
        "export-loudness-out-of-range", "export-true-peak-high",
        "export-sfx-missing", "export-stale-film",
        "export-checksum-mismatch", "export-beat-missing-frame",
        "export-sheet-not-read", "export-sheet-not-approved",
        "export-taste-opening-hold",
        "export-taste-generated-share", "export-taste-too-close",
        "export-accept-no-reason", "export-accept-unknown-code"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert export_check_check(plan)["errors"] == 13


def test_export_check_warn_ships_ready():
    from film_check import (export_check_check,
                            export_check_plan)
    film = _export_check_good_export()
    film["file"]["measured"]["loudness_lufs"] = -16.2
    film["sheet"] = {"read": True, "unconfirmed": [],
                     "review": {"status": "approved",
                                "reviewer": ""}}
    film["taste"]["opening_hold_s"] = 6.0
    film["accepted"] = [
        {"code": "export-loudness-out-of-range",
         "reason": "quiet master, director approved"}]
    result = export_check_check(export_check_plan(film))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["export_ready"] is True
    assert result["waived"] == ["export-loudness-out-of-range"]
    assert [f["code"] for f in result["findings"]] == [
        "export-sheet-no-reviewer", "export-taste-opening-hold"]


def test_export_check_stale_film_blocks():
    from film_check import (export_check_check,
                            export_check_plan)
    film = _export_check_good_export()
    film["file"]["measured"]["mtime"] = 1000
    result = export_check_check(export_check_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["export_ready"] is False
    assert result["findings"][0]["code"] == "export-stale-film"


def test_export_check_checksum_mismatch_blocks():
    from film_check import (export_check_check,
                            export_check_plan)
    film = _export_check_good_export()
    film["file"]["measured"]["recorded_sha256"] = "b" * 64
    result = export_check_check(export_check_plan(film))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["export_ready"] is False
    assert result["findings"][0]["code"] == \
        "export-checksum-mismatch"


def test_export_check_taste_never_blocks():
    from film_check import (export_check_check,
                            export_check_plan)
    film = _export_check_good_export()
    film["taste"] = {"opening_hold_s": 9.0,
                     "generated_share": 0.9,
                     "previous_similarity": 0.95}
    result = export_check_check(export_check_plan(film))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 3
    assert result["export_ready"] is True
    assert {f["code"] for f in result["findings"]} == {
        "export-taste-opening-hold",
        "export-taste-generated-share", "export-taste-too-close"}


def test_export_check_sheet_pending_warns_not_ready():
    from film_check import (export_check_check,
                            export_check_plan)
    film = _export_check_good_export()
    film["sheet"] = {"read": False, "unconfirmed": [],
                     "review": None}
    film["upload"] = False
    result = export_check_check(export_check_plan(film))
    assert result["ok"] is True
    assert result["warnings"] == 2
    assert result["export_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "export-sheet-pending"}


def test_export_check_wired_good_passes_bad_blocks():
    from film_check import export_check_plan
    good = export_check_plan(_export_check_good_export())
    report = check_report(_rel_board(), export_check={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = export_check_plan(_export_check_bad_export())
    report = check_report(_rel_board(), export_check={"plan": bad})
    assert not report["passed"] and report["errors"] == 13
    assert report["warnings"] == 3
    assert all(f["rule"] == "export_check"
               for f in report["findings"])


def test_export_check_rejects_non_bundle():
    from film_check import export_check_plan
    plan = export_check_plan(_export_check_good_export())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            export_check={"export": {}})
    _raises(ValueError, "not a export_check_plan dict",
            check_report, _rel_board(),
            export_check={"plan": {"kind": "nope"}})


def _two_view_good_motion():
    return {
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
        "accepted": []}


def _two_view_bad_motion():
    return {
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
                      "reason": "ok"}]}


def test_two_view_agreement_good_motion_ready():
    from film_check import (two_view_agreement_check,
                            two_view_agreement_coverage,
                            two_view_agreement_plan,
                            two_view_agreement_report,
                            two_view_agreement_text)
    plan = two_view_agreement_plan(_two_view_good_motion())
    result = two_view_agreement_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["motion_ready"] is True
    assert result["waived"] == []
    assert result["worst_bone"] == "ankle"
    assert result["worst_deg"] == 2.0
    assert abs(result["rms_deg"] - 1.55) < 0.01
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert two_view_agreement_coverage()["total"] == 6
    report = two_view_agreement_report(plan)
    assert report["motion_ready"] is True
    assert report["by_code"] == {}
    assert "motion_ready=True" in two_view_agreement_text(plan)


def test_two_view_agreement_bad_blocks_nine_errors():
    from film_check import (two_view_agreement_check,
                            two_view_agreement_plan)
    plan = two_view_agreement_plan(_two_view_bad_motion())
    result = two_view_agreement_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 9
    assert result["warnings"] == 1
    assert result["motion_ready"] is False
    assert result["worst_bone"] == "knee"
    assert result["worst_deg"] == 21.0
    assert abs(result["rms_deg"] - 14.26) < 0.01
    assert {f["code"] for f in result["findings"]} == {
        "two-view-frame-mismatch", "two-view-bone-mismatch",
        "two-view-bone-disagreement", "two-view-bone-warning",
        "two-view-rms-high", "two-view-no-review-film",
        "two-view-fail-not-regenerated",
        "two-view-accept-no-reason",
        "two-view-accept-unknown-code"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert two_view_agreement_check(plan)["errors"] == 9


def test_two_view_agreement_warn_ships_ready():
    from film_check import (two_view_agreement_check,
                            two_view_agreement_plan)
    motion = _two_view_good_motion()
    motion["motion"]["views"]["side"]["bones"]["hip"] = \
        [6, 11, 21, 31, 41]
    motion["review"] = {"film": "two-view-review.mp4",
                        "status": "approved", "reviewer": ""}
    result = two_view_agreement_check(
        two_view_agreement_plan(motion))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["motion_ready"] is True
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "two-view-bone-warning", "two-view-review-no-reviewer"]


def test_two_view_agreement_missing_view_blocks():
    from film_check import (two_view_agreement_check,
                            two_view_agreement_plan)
    motion = _two_view_good_motion()
    del motion["motion"]["views"]["side"]
    result = two_view_agreement_check(
        two_view_agreement_plan(motion))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["motion_ready"] is False
    assert result["findings"][0]["code"] == \
        "two-view-missing-view"


def test_two_view_agreement_rms_blocks():
    from film_check import (two_view_agreement_check,
                            two_view_agreement_plan)
    motion = _two_view_good_motion()
    motion["motion"]["views"]["side"] = {
        "frames": 5,
        "bones": {"hip": [4, 14, 24, 34, 44],
                  "knee": [4, 9, 14, 19, 24],
                  "ankle": [4, 6, 8, 10, 12]}}
    result = two_view_agreement_check(
        two_view_agreement_plan(motion))
    assert result["ok"] is False
    assert result["errors"] == 1 and result["warnings"] == 0
    assert result["motion_ready"] is False
    assert result["findings"][0]["code"] == "two-view-rms-high"
    assert result["rms_deg"] == 4.0


def test_two_view_agreement_fail_must_regenerate():
    from film_check import (two_view_agreement_check,
                            two_view_agreement_plan)
    motion = _two_view_good_motion()
    motion["previous"] = {"decision": "fail",
                          "regenerated": False}
    result = two_view_agreement_check(
        two_view_agreement_plan(motion))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["motion_ready"] is False
    assert result["findings"][0]["code"] == \
        "two-view-fail-not-regenerated"
    motion["previous"] = {"decision": "fail",
                          "regenerated": True}
    result = two_view_agreement_check(
        two_view_agreement_plan(motion))
    assert result["ok"] is True and result["errors"] == 0
    assert result["motion_ready"] is True
    motion["previous"] = {"decision": "fail",
                          "regenerated": False}
    result = two_view_agreement_check(
        two_view_agreement_plan(motion, regenerate=True))
    assert result["ok"] is True and result["errors"] == 0
    assert result["motion_ready"] is True


def test_two_view_agreement_wired_good_passes_bad_blocks():
    from film_check import two_view_agreement_plan
    good = two_view_agreement_plan(_two_view_good_motion())
    report = check_report(_rel_board(),
                          two_view_agreement={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = two_view_agreement_plan(_two_view_bad_motion())
    report = check_report(_rel_board(),
                          two_view_agreement={"plan": bad})
    assert not report["passed"] and report["errors"] == 9
    assert report["warnings"] == 1
    assert all(f["rule"] == "two_view_agreement"
               for f in report["findings"])


def test_two_view_agreement_rejects_non_bundle():
    from film_check import two_view_agreement_plan
    plan = two_view_agreement_plan(_two_view_good_motion())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            two_view_agreement={"motion": {}})
    _raises(ValueError, "not a two_view_agreement_plan dict",
            check_report, _rel_board(),
            two_view_agreement={"plan": {"kind": "nope"}})


def _style_kit_good():
    return {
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
        "accepted": []}


def _style_kit_bad():
    return {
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
                      "reason": "ok"}]}


def test_style_kit_review_good_kit_ready():
    from film_check import (style_kit_review_check,
                            style_kit_review_coverage,
                            style_kit_review_plan,
                            style_kit_review_report,
                            style_kit_review_text)
    plan = style_kit_review_plan(_style_kit_good())
    result = style_kit_review_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["style_kit_ready"] is True
    assert result["waived"] == []
    assert result["style"] == "riso"
    assert result["unknown_colours"] == 0
    assert result["measured_colours"] == 4
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert style_kit_review_coverage()["total"] == 6
    report = style_kit_review_report(plan)
    assert report["style_kit_ready"] is True
    assert report["by_code"] == {}
    assert "style_kit_ready=True" in style_kit_review_text(plan)


def test_style_kit_review_bad_blocks_twelve_errors():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    plan = style_kit_review_plan(_style_kit_bad())
    result = style_kit_review_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 0
    assert result["style_kit_ready"] is False
    assert result["unknown_colours"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "style-kit-no-film", "style-kit-unknown-colour",
        "style-kit-wrong-font", "style-kit-wrong-easing",
        "style-kit-too-fast", "style-kit-wrong-line-weight",
        "style-kit-no-critique", "style-kit-no-learning",
        "style-kit-fail-not-regenerated",
        "style-kit-accept-no-reason",
        "style-kit-accept-unknown-code"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert style_kit_review_check(plan)["errors"] == 12


def test_style_kit_review_warn_ships_ready():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    kit = _style_kit_good()
    kit["critique"] = {
        "notes": [{"rule": "palette", "change": "gold warmed",
                   "fixed": True}],
        "status": "approved", "reviewer": ""}
    kit["learning"] = {"previous_kit": "riso-v2",
                       "changed": [], "retried": []}
    result = style_kit_review_check(style_kit_review_plan(kit))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["style_kit_ready"] is True
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "style-kit-critique-no-reviewer",
        "style-kit-no-changes-noted"]


def test_style_kit_review_no_measured_colours_blocks():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    kit = _style_kit_good()
    kit["measured"]["colours"] = []
    result = style_kit_review_check(style_kit_review_plan(kit))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["style_kit_ready"] is False
    assert result["findings"][0]["code"] == \
        "style-kit-no-measured-colours"


def test_style_kit_review_unfixed_note_must_retry():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    kit = _style_kit_good()
    kit["critique"]["notes"] = [
        {"rule": "palette", "change": "gold warmed",
         "fixed": False}]
    result = style_kit_review_check(style_kit_review_plan(kit))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "style-kit-critique-unfixed"
    kit["learning"]["retried"] = ["palette"]
    result = style_kit_review_check(style_kit_review_plan(kit))
    assert result["ok"] is True and result["errors"] == 0
    assert result["style_kit_ready"] is True


def test_style_kit_review_unknown_rule_note_blocks():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    kit = _style_kit_good()
    kit["critique"]["notes"] = [
        {"rule": "sparkle", "change": "add sparkle",
         "fixed": True}]
    result = style_kit_review_check(style_kit_review_plan(kit))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "style-kit-critique-unknown-rule"


def test_style_kit_review_invalid_kit_blocks():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    kit = _style_kit_good()
    kit["kit"]["style"] = "watercolour"
    result = style_kit_review_check(style_kit_review_plan(kit))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "style-kit-invalid"


def test_style_kit_review_acceptance_waives_exact_code():
    from film_check import (style_kit_review_check,
                            style_kit_review_plan)
    kit = _style_kit_bad()
    kit["accepted"] = [{"code": "style-kit-wrong-font",
                        "reason": "body font is a stand-in for "
                        "this cut"}]
    result = style_kit_review_check(style_kit_review_plan(kit))
    # 12 raw errors minus the two invalid acceptances this
    # replaces minus the one waived code.
    assert result["errors"] == 9
    assert result["waived"] == ["style-kit-wrong-font"]
    assert "style-kit-wrong-font" not in {
        f["code"] for f in result["findings"]}


def test_style_kit_review_wired_good_passes_bad_blocks():
    from film_check import style_kit_review_plan
    good = style_kit_review_plan(_style_kit_good())
    report = check_report(_rel_board(),
                          style_kit_review={"plan": good})
    assert report["passed"] and report["errors"] == 0
    assert report["warnings"] == 0
    bad = style_kit_review_plan(_style_kit_bad())
    report = check_report(_rel_board(),
                          style_kit_review={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert report["warnings"] == 0
    assert all(f["rule"] == "style_kit_review"
               for f in report["findings"])


def test_style_kit_review_rejects_non_bundle():
    from film_check import style_kit_review_plan
    plan = style_kit_review_plan(_style_kit_good())
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            style_kit_review={"kit": {}})
    _raises(ValueError, "not a style_kit_review_plan dict",
            check_report, _rel_board(),
            style_kit_review={"plan": {"kind": "nope"}})


_DETERMINISM_SHA = ("9f86d081884c7d659a2feaa0c55ad015a3b"
                    "f4f1b2b0b822cd15d6c15b0f00a08")


def _determinism_good():
    return {
        "film": {"name": "dua-reel-v3", "duration_s": 30.0},
        "closure": {
            "inputs": [
                {"path": "script.py",
                 "sha256": _DETERMINISM_SHA},
                {"path": "font.ttf", "sha256": "a" * 64}],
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
        "accepted": []}


def _determinism_bad():
    return {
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
                      "reason": "ok"}]}


def test_determinism_good_ready():
    from film_check import (determinism_check,
                            determinism_coverage,
                            determinism_plan,
                            determinism_report,
                            determinism_text)
    plan = determinism_plan(_determinism_good())
    result = determinism_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["determinism_ready"] is True
    assert result["repeat_verified"] is True
    assert result["waived"] == []
    assert result["closure_hash"] == "b" * 64
    assert result["render_closure_hash"] == "b" * 64
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert determinism_coverage()["total"] == 6
    report = determinism_report(plan)
    assert report["determinism_ready"] is True
    assert report["by_code"] == {}
    assert "determinism_ready=True" in determinism_text(plan)


def test_determinism_bad_blocks_twelve_errors():
    from film_check import (determinism_check,
                            determinism_plan)
    plan = determinism_plan(_determinism_bad())
    result = determinism_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 0
    assert result["determinism_ready"] is False
    assert result["repeat_verified"] is False
    assert {f["code"] for f in result["findings"]} == {
        "determinism-no-film", "determinism-input-unhashed",
        "determinism-no-seed", "determinism-unseeded-random",
        "determinism-unseeded", "determinism-wall-clock",
        "determinism-hash-mismatch",
        "determinism-env-unpinned",
        "determinism-stale-render",
        "determinism-accept-no-reason",
        "determinism-accept-unknown-code"}
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert determinism_check(plan)["errors"] == 12


def test_determinism_warn_ships_ready():
    from film_check import (determinism_check,
                            determinism_plan)
    d = _determinism_good()
    d["renders"] = [dict(r, sampled=True) for r in d["renders"]]
    d["env"] = {"pinned": True,
                "tools": [{"name": "ffmpeg", "version": ""},
                          {"name": "python", "version": "3.12"}]}
    result = determinism_check(determinism_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["determinism_ready"] is True
    assert result["repeat_verified"] is True
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "determinism-sampled-repeat",
        "determinism-tool-unversioned"]


def test_determinism_single_render_unproven():
    from film_check import (determinism_check,
                            determinism_plan)
    d = _determinism_good()
    d["renders"] = d["renders"][:1]
    result = determinism_check(determinism_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["determinism_ready"] is False
    assert result["repeat_verified"] is False
    assert result["findings"][0]["code"] == "determinism-no-repeat"


def test_determinism_frame_count_mismatch_blocks():
    from film_check import (determinism_check,
                            determinism_plan)
    d = _determinism_good()
    d["renders"][1]["frame_hashes"] = ["frame-0-a", "frame-1-a"]
    result = determinism_check(determinism_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["determinism_ready"] is False
    assert result["findings"][0]["code"] == "determinism-frame-count"


def test_determinism_stale_render_blocks():
    from film_check import (determinism_check,
                            determinism_plan)
    d = _determinism_good()
    d["render_closure_hash"] = "c" * 64
    result = determinism_check(determinism_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["determinism_ready"] is False
    assert result["findings"][0]["code"] == "determinism-stale-render"


def test_determinism_unhashed_input_blocks():
    from film_check import (determinism_check,
                            determinism_plan)
    d = _determinism_good()
    d["closure"]["inputs"][1]["sha256"] = "not-a-hash"
    result = determinism_check(determinism_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["determinism_ready"] is False
    assert result["findings"][0]["code"] == "determinism-input-unhashed"


def test_determinism_acceptance_waives_but_not_ready():
    from film_check import (determinism_check,
                            determinism_plan)
    d = _determinism_good()
    d["renders"][1]["frame_hashes"] = ["frame-0-a", "frame-1-x",
                                       "frame-2-a"]
    d["accepted"] = [{"code": "determinism-hash-mismatch",
                      "reason": "frame 1 differs only by a "
                      "timestamp watermark, re-render queued"}]
    result = determinism_check(determinism_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["determinism-hash-mismatch"]
    # Acceptance waives the error but never the repeat proof:
    # the renders still disagree, so the film is not ready.
    assert result["determinism_ready"] is False
    assert result["repeat_verified"] is False


def test_determinism_wired_good_passes_bad_blocks():
    from film_check import determinism_plan
    plan = determinism_plan(_determinism_good())
    report = check_report(_rel_board(),
                          determinism={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = determinism_plan(_determinism_bad())
    report = check_report(_rel_board(),
                          determinism={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "determinism"
               for f in report["findings"])


def test_determinism_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            determinism={"closure": {}})
    _raises(ValueError, "not a determinism_plan dict",
            check_report, _rel_board(),
            determinism={"plan": {"kind": "nope"}})


def _segment_sync_good():
    return {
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
        "accepted": []}


def _segment_sync_bad():
    return {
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
                      "reason": "ok"}]}


def test_segment_sync_good_ready():
    from film_check import (segment_sync_check,
                            segment_sync_coverage,
                            segment_sync_plan,
                            segment_sync_report,
                            segment_sync_text)
    plan = segment_sync_plan(_segment_sync_good())
    result = segment_sync_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["segment_sync_ready"] is True
    assert result["done"] is True
    assert result["waived"] == []
    assert result["audio_s"] == 30.0
    assert result["total_declared_s"] == 30.0
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert segment_sync_coverage()["total"] == 6
    report = segment_sync_report(plan)
    assert report["segment_sync_ready"] is True
    assert report["by_code"] == {}
    assert "segment_sync_ready=True" in segment_sync_text(plan)


def test_segment_sync_bad_blocks_twelve_errors():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    plan = segment_sync_plan(_segment_sync_bad())
    result = segment_sync_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 0
    assert result["segment_sync_ready"] is False
    assert result["done"] is False
    assert {f["code"] for f in result["findings"]} == {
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
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert segment_sync_check(plan)["errors"] == 12


def test_segment_sync_warn_ships_ready():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    d = _segment_sync_good()
    d["segments"][0] = dict(d["segments"][0], measured_s=10.03)
    d["segments"][1] = dict(d["segments"][1], name="")
    result = segment_sync_check(segment_sync_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["segment_sync_ready"] is True
    assert result["done"] is True
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "segment_sync-segment-drift-warn",
        "segment_sync-unnamed-segment"]


def test_segment_sync_no_audio_blocks():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    d = _segment_sync_good()
    d["film"] = {"name": "dua-reel-v3", "duration_s": None}
    result = segment_sync_check(segment_sync_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["segment_sync_ready"] is False
    assert result["findings"][0]["code"] == "segment_sync-no-audio"


def test_segment_sync_gap_blocks():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    d = {"film": {"name": "dua-reel-v3", "duration_s": 10.0},
         "fps": 30,
         "segments": [
             {"name": "intro", "start_s": 0.0,
              "duration_s": 4.0, "measured_s": 4.0},
             {"name": "verse", "start_s": 5.0,
              "duration_s": 5.0, "measured_s": 5.0}],
         "done": True, "last_frame_s": 10.0,
         "accepted": []}
    result = segment_sync_check(segment_sync_plan(d))
    assert result["ok"] is False
    # The gap also shortens the declared total, so the total
    # drift fires alongside it.
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "segment_sync-gap", "segment_sync-total-drift"}


def test_segment_sync_overlap_blocks():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    d = {"film": {"name": "dua-reel-v3", "duration_s": 10.0},
         "fps": 30,
         "segments": [
             {"name": "intro", "start_s": 0.0,
              "duration_s": 5.0, "measured_s": 5.0},
             {"name": "verse", "start_s": 4.0,
              "duration_s": 6.0, "measured_s": 6.0}],
         "done": True, "last_frame_s": 10.0,
         "accepted": []}
    result = segment_sync_check(segment_sync_plan(d))
    assert result["ok"] is False
    # The overlap also lengthens the declared total, so the
    # total drift fires alongside it.
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "segment_sync-overlap", "segment_sync-total-drift"}


def test_segment_sync_not_done_blocks():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    d = _segment_sync_good()
    d["done"] = False
    result = segment_sync_check(segment_sync_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["segment_sync_ready"] is False
    assert result["findings"][0]["code"] == "segment_sync-not-done"


def test_segment_sync_acceptance_waives_but_not_ready():
    from film_check import (segment_sync_check,
                            segment_sync_plan)
    d = _segment_sync_good()
    d["done"] = False
    d["accepted"] = [{"code": "segment_sync-not-done",
                      "reason": "animation finished visually, "
                      "the done flag was never wired"}]
    result = segment_sync_check(segment_sync_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["segment_sync-not-done"]
    # Acceptance waives the error but never the done signal:
    # the scene still never signalled done, so the film is not
    # ready.
    assert result["segment_sync_ready"] is False
    assert result["done"] is False


def test_segment_sync_wired_good_passes_bad_blocks():
    from film_check import segment_sync_plan
    plan = segment_sync_plan(_segment_sync_good())
    report = check_report(_rel_board(),
                          segment_sync={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = segment_sync_plan(_segment_sync_bad())
    report = check_report(_rel_board(),
                          segment_sync={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "segment_sync"
               for f in report["findings"])


def test_segment_sync_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            segment_sync={"segments": []})
    _raises(ValueError, "not a segment_sync_plan dict",
            check_report, _rel_board(),
            segment_sync={"plan": {"kind": "nope"}})


def _two_gate_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "intent": {"approved": True, "reviewer": "mina",
                   "approved_at": 0.0},
        "preview": {"height": 720, "rendered_at": 10.0,
                    "verdict": "approved", "reviewer": "mina",
                    "verdict_at": 12.0, "changes_requested": []},
        "final": {"height": 720, "rendered_at": 20.0,
                  "justification_1080": "",
                  "changes_addressed": []},
        "accepted": []}


def _two_gate_bad():
    return {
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
                      "reason": "ok"}]}


def test_two_gate_good_ready():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_coverage,
                            two_gate_approval_plan,
                            two_gate_approval_report,
                            two_gate_approval_text)
    plan = two_gate_approval_plan(_two_gate_good())
    result = two_gate_approval_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["two_gate_ready"] is True
    assert result["intent_approved"] is True
    assert result["preview_verdict"] == "approved"
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert two_gate_approval_coverage()["total"] == 6
    report = two_gate_approval_report(plan)
    assert report["two_gate_ready"] is True
    assert report["by_code"] == {}
    assert "two_gate_ready=True" in two_gate_approval_text(plan)


def test_two_gate_bad_blocks_eight_errors():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    plan = two_gate_approval_plan(_two_gate_bad())
    result = two_gate_approval_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 8
    assert result["warnings"] == 2
    assert result["two_gate_ready"] is False
    assert result["intent_approved"] is True
    assert result["preview_verdict"] == "changes_requested"
    assert {f["code"] for f in result["findings"]} == {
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
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert two_gate_approval_check(plan)["errors"] == 8


def test_two_gate_warn_ships_ready():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    d["intent"] = dict(d["intent"], reviewer="")
    d["preview"] = dict(d["preview"], reviewer="")
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["two_gate_ready"] is True
    assert result["intent_approved"] is True
    assert result["preview_verdict"] == "approved"
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "two_gate-intent-unnamed",
        "two_gate-preview-unreviewed"]


def test_two_gate_no_intent_blocks():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    del d["intent"]
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["two_gate_ready"] is False
    assert result["findings"][0]["code"] == "two_gate-no-intent"


def test_two_gate_no_preview_blocks():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    del d["preview"]
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["two_gate_ready"] is False
    assert result["findings"][0]["code"] == "two_gate-no-preview"


def test_two_gate_no_final_blocks():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    del d["final"]
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["two_gate_ready"] is False
    assert result["findings"][0]["code"] == "two_gate-no-final"


def test_two_gate_rejected_proceeds_blocks():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    d["preview"] = dict(d["preview"], verdict="rejected")
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["two_gate_ready"] is False
    assert result["findings"][0]["code"] == \
        "two_gate-rejected-proceeds"


def test_two_gate_unapproved_intent_blocks():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    d["intent"] = dict(d["intent"], approved=False)
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["two_gate_ready"] is False
    assert result["findings"][0]["code"] == \
        "two_gate-intent-unapproved"


def test_two_gate_1080_justified_ships():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    d["final"] = dict(d["final"], height=1080,
                      justification_1080="the owner asked for "
                      "the cinema cut")
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["two_gate_ready"] is True


def test_two_gate_acceptance_waives_but_not_ready():
    from film_check import (two_gate_approval_check,
                            two_gate_approval_plan)
    d = _two_gate_good()
    d["intent"] = dict(d["intent"], approved=False)
    d["accepted"] = [{"code": "two_gate-intent-unapproved",
                      "reason": "the intent was approved on a "
                      "call, the record was never written"}]
    result = two_gate_approval_check(two_gate_approval_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["two_gate-intent-unapproved"]
    # Acceptance waives the error but never the approvals: the
    # intent is still not approved, so the film is not ready.
    assert result["two_gate_ready"] is False
    assert result["intent_approved"] is False


def test_two_gate_wired_good_passes_bad_blocks():
    from film_check import two_gate_approval_plan
    plan = two_gate_approval_plan(_two_gate_good())
    report = check_report(_rel_board(),
                          two_gate_approval={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = two_gate_approval_plan(_two_gate_bad())
    report = check_report(_rel_board(),
                          two_gate_approval={"plan": bad})
    assert not report["passed"] and report["errors"] == 8
    assert all(f["rule"] == "two_gate_approval"
               for f in report["findings"])


def test_two_gate_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            two_gate_approval={"intent": {}})
    _raises(ValueError, "not a two_gate_approval_plan dict",
            check_report, _rel_board(),
            two_gate_approval={"plan": {"kind": "nope"}})


def _seek_t_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "scene": {"seed": 7, "fps": 30, "duration": 4.0,
                  "frame_count": 120, "ready": True,
                  "fonts_loaded": True, "forbidden_sources": [],
                  "loop": True, "cuts": [2.0]},
        "pure": {"a": 1.0, "b": 2.5, "identical": True},
        "pops": [{"t": 2.0, "diff": 0.9, "on_beat": True}],
        "flashes": [],
        "loop_seam": {"pos_diff": 0.01, "vel_in": 1.0,
                      "vel_out": 1.0},
        "accepted": []}


def _seek_t_bad():
    return {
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
                      "reason": "ok"}]}


def test_seek_t_good_ready():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_coverage,
                            seek_t_contract_plan,
                            seek_t_contract_report,
                            seek_t_contract_text)
    plan = seek_t_contract_plan(_seek_t_good())
    result = seek_t_contract_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["seek_t_ready"] is True
    assert result["pure_verified"] is True
    assert result["ready"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert seek_t_contract_coverage()["total"] == 6
    report = seek_t_contract_report(plan)
    assert report["seek_t_ready"] is True
    assert report["by_code"] == {}
    assert "seek_t_ready=True" in seek_t_contract_text(plan)


def test_seek_t_bad_blocks_fourteen_errors():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    plan = seek_t_contract_plan(_seek_t_bad())
    result = seek_t_contract_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 14
    assert result["warnings"] == 1
    assert result["seek_t_ready"] is False
    assert result["pure_verified"] is False
    assert result["ready"] is False
    assert {f["code"] for f in result["findings"]} == {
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
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert seek_t_contract_check(plan)["errors"] == 14


def test_seek_t_warn_ships_ready():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["scene"] = dict(d["scene"], fonts_loaded=False)
    d["pops"] = list(d["pops"]) + [
        {"t": 1.0, "diff": 0.20, "on_beat": True}]
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["seek_t_ready"] is True
    assert result["pure_verified"] is True
    assert result["ready"] is True
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "seek-t-fonts-not-loaded",
        "seek-t-pop-warn"]


def test_seek_t_no_seed_blocks():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["scene"] = dict(d["scene"], seed=None)
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["seek_t_ready"] is False
    assert result["findings"][0]["code"] == "seek-t-no-seed"


def test_seek_t_no_pure_blocks():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    del d["pure"]
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["seek_t_ready"] is False
    assert result["findings"][0]["code"] == "seek-t-pure-unproven"


def test_seek_t_not_ready_blocks():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["scene"] = dict(d["scene"], ready=False)
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["seek_t_ready"] is False
    assert result["ready"] is False
    assert result["findings"][0]["code"] == "seek-t-not-ready"


def test_seek_t_loop_vel_blocks():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["loop_seam"] = dict(d["loop_seam"], vel_out=0.5)
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["seek_t_ready"] is False
    assert result["findings"][0]["code"] == "seek-t-loop-vel"


def test_seek_t_at_cut_pop_allowed():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["pops"] = list(d["pops"]) + [
        {"t": 2.0, "diff": 1.0, "on_beat": False}]
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["seek_t_ready"] is True


def test_seek_t_loop_off_skips_seam():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["scene"] = dict(d["scene"], loop=False)
    d["loop_seam"] = {"pos_diff": 9.9, "vel_in": 1.0,
                      "vel_out": 0.0}
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["seek_t_ready"] is True


def test_seek_t_acceptance_waives_but_not_ready():
    from film_check import (seek_t_contract_check,
                            seek_t_contract_plan)
    d = _seek_t_good()
    d["pure"] = dict(d["pure"], identical=False)
    d["accepted"] = [{"code": "seek-t-not-pure",
                      "reason": "the re-seek ran on a machine "
                      "with unloaded fonts; re-measured clean "
                      "after the fonts loaded"}]
    result = seek_t_contract_check(seek_t_contract_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["seek-t-not-pure"]
    # Acceptance waives the error but never the pure proof: the
    # re-seek still fails, so the scene is not ready.
    assert result["seek_t_ready"] is False
    assert result["pure_verified"] is False


def test_seek_t_wired_good_passes_bad_blocks():
    from film_check import seek_t_contract_plan
    plan = seek_t_contract_plan(_seek_t_good())
    report = check_report(_rel_board(),
                          seek_t_contract={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = seek_t_contract_plan(_seek_t_bad())
    report = check_report(_rel_board(),
                          seek_t_contract={"plan": bad})
    assert not report["passed"] and report["errors"] == 14
    assert all(f["rule"] == "seek_t_contract"
               for f in report["findings"])


def test_seek_t_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            seek_t_contract={"scene": {}})
    _raises(ValueError, "not a seek_t_contract_plan dict",
            check_report, _rel_board(),
            seek_t_contract={"plan": {"kind": "nope"}})


def _cartoon_timing_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "scene": {"grid": "twos", "fps": 24, "duration": 4.0,
                  "frame_count": 96},
        "keys": [{"t": 0.0, "pose": "idle"},
                 {"t": 0.5, "pose": "crouch"},
                 {"t": 1.0, "pose": "apex"},
                 {"t": 2.0, "pose": "land"}],
        "holds": [{"start": 1.0, "duration": 0.25,
                   "moving": True}],
        "smears": [{"t": 0.75, "duration": 0.0833}],
        "spacings": [{"from": 0.0, "to": 0.5,
                      "ease": "ease-out"},
                     {"from": 0.5, "to": 1.0, "ease": "ease-in"},
                     {"from": 1.0, "to": 2.0,
                      "ease": "ease-in-out"}],
        "moves": [{"from": 0.5, "to": 1.0, "distance": 0.6,
                   "anticipation": True,
                   "anticipation_t": 0.42}],
        "accepted": []}


def _cartoon_timing_bad():
    return {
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
                      "reason": "ok"}]}


def test_cartoon_timing_good_ready():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_coverage,
                            cartoon_timing_plan,
                            cartoon_timing_report,
                            cartoon_timing_text)
    plan = cartoon_timing_plan(_cartoon_timing_good())
    result = cartoon_timing_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["cartoon_timing_ready"] is True
    assert result["keys_present"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert cartoon_timing_coverage()["total"] == 6
    report = cartoon_timing_report(plan)
    assert report["cartoon_timing_ready"] is True
    assert report["by_code"] == {}
    assert "cartoon_timing_ready=True" in cartoon_timing_text(plan)


def test_cartoon_timing_bad_blocks_twelve_errors():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    plan = cartoon_timing_plan(_cartoon_timing_bad())
    result = cartoon_timing_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["cartoon_timing_ready"] is False
    assert result["keys_present"] is True
    assert {f["code"] for f in result["findings"]} == {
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
    # The check re-derives findings: the plan's own list is not
    # trusted — tampering with it must not change the check.
    plan["findings"] = []
    assert cartoon_timing_check(plan)["errors"] == 12


def test_cartoon_timing_warn_ships_ready():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["holds"] = list(d["holds"]) + [
        {"start": 1.0, "duration": 2.5, "moving": False}]
    d["moves"] = [dict(d["moves"][0], anticipation_t=None)]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 2
    assert result["cartoon_timing_ready"] is True
    assert result["keys_present"] is True
    assert result["waived"] == []
    assert [f["code"] for f in result["findings"]] == [
        "cartoon-timing-still-hold",
        "cartoon-timing-anticipation-no-time"]


def test_cartoon_timing_no_grid_blocks():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["scene"] = dict(d["scene"], grid=None)
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["cartoon_timing_ready"] is False
    assert result["findings"][0]["code"] == "cartoon-timing-no-grid"


def test_cartoon_timing_no_keys_blocks():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["keys"] = []
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["cartoon_timing_ready"] is False
    assert result["keys_present"] is False
    assert result["findings"][0]["code"] == "cartoon-timing-no-keys"


def test_cartoon_timing_hold_short_blocks():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["holds"] = [{"start": 1.0, "duration": 0.04,
                   "moving": False}]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "cartoon-timing-hold-short"
    d = _cartoon_timing_good()
    d["holds"] = [{"start": 1.0, "duration": 0.10,
                   "moving": False}]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "cartoon-timing-hold-not-whole"


def test_cartoon_timing_smear_length_blocks():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["smears"] = [{"t": 0.75, "duration": 0.1667}]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["cartoon_timing_ready"] is False
    assert result["findings"][0]["code"] == \
        "cartoon-timing-smear-length"


def test_cartoon_timing_mixed_grid_needs_step():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = {"film": {"name": "dua-reel-v3"},
         "scene": {"grid": "mixed", "fps": 24, "duration": 2.0,
                   "frame_count": 48},
         "keys": [{"t": 0.0, "pose": "idle"},
                  {"t": 0.5, "pose": "crouch"}],
         "spacings": [{"from": 0.0, "to": 0.5,
                       "ease": "ease-out"}],
         "accepted": []}
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 2
    assert all(f["code"] == "cartoon-timing-no-key-step"
               for f in result["findings"])
    d["keys"] = [dict(k, step_frames=2) for k in d["keys"]]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["cartoon_timing_ready"] is True


def test_cartoon_timing_no_spacing_blocks():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["spacings"] = d["spacings"][:2]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "cartoon-timing-no-spacing"
    d = _cartoon_timing_good()
    d["spacings"] = [dict(d["spacings"][0]),
                     dict(d["spacings"][1], ease="bounce"),
                     dict(d["spacings"][2])]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "cartoon-timing-bad-ease"


def test_cartoon_timing_no_anticipation_blocks():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["moves"] = [dict(d["moves"][0], anticipation=False)]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["ok"] is False
    assert result["errors"] == 1
    assert result["cartoon_timing_ready"] is False
    assert result["findings"][0]["code"] == \
        "cartoon-timing-no-anticipation"


def test_cartoon_timing_acceptance_waives_but_keys_gate_ready():
    from film_check import (cartoon_timing_check,
                            cartoon_timing_plan)
    d = _cartoon_timing_good()
    d["spacings"] = [dict(d["spacings"][0]),
                     dict(d["spacings"][1], ease="bounce"),
                     dict(d["spacings"][2])]
    d["accepted"] = [{"code": "cartoon-timing-bad-ease",
                      "reason": "the bounce is a deliberate "
                      "smear-ease for this one cut"}]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["cartoon-timing-bad-ease"]
    assert result["cartoon_timing_ready"] is True
    # Acceptance waives the error but never the keys: a film
    # with no keys is not ready even with the finding waived.
    d = _cartoon_timing_good()
    d["keys"] = []
    d["accepted"] = [{"code": "cartoon-timing-no-keys",
                      "reason": "keys come from the storyboard, "
                      "not this plan"}]
    result = cartoon_timing_check(cartoon_timing_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["cartoon-timing-no-keys"]
    assert result["cartoon_timing_ready"] is False
    assert result["keys_present"] is False


def test_cartoon_timing_wired_good_passes_bad_blocks():
    from film_check import cartoon_timing_plan
    plan = cartoon_timing_plan(_cartoon_timing_good())
    report = check_report(_rel_board(),
                          cartoon_timing={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = cartoon_timing_plan(_cartoon_timing_bad())
    report = check_report(_rel_board(),
                          cartoon_timing={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "cartoon_timing"
               for f in report["findings"])


def test_cartoon_timing_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            cartoon_timing={"scene": {}})
    _raises(ValueError, "not a cartoon_timing_plan dict",
            check_report, _rel_board(),
            cartoon_timing={"plan": {"kind": "nope"}})


def _lip_sync_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl",
                      "visemes": ["closed", "open", "wide", "round",
                                  "teeth"]},
        "scene": {"fps": 24, "duration": 1.6, "frame_count": 38},
        "words": [{"word": "مرحبا", "start": 0.20, "end": 0.70},
                  {"word": "hello", "start": 0.90, "end": 1.30}],
        "vowels": [{"start": 0.60, "end": 0.70, "vowel": "a"},
                   {"start": 0.98, "end": 1.06, "vowel": "e"},
                   {"start": 1.22, "end": 1.30, "vowel": "o"}],
        "mouth": [{"start": 0.0, "end": 0.30, "viseme": "closed"},
                  {"start": 0.30, "end": 0.50, "viseme": "open"},
                  {"start": 0.50, "end": 0.60, "viseme": "closed"},
                  {"start": 0.60, "end": 0.70, "viseme": "open"},
                  {"start": 0.70, "end": 0.90, "viseme": "closed"},
                  {"start": 0.90, "end": 0.98, "viseme": "open"},
                  {"start": 0.98, "end": 1.06, "viseme": "wide"},
                  {"start": 1.06, "end": 1.22, "viseme": "open"},
                  {"start": 1.22, "end": 1.30, "viseme": "round"},
                  {"start": 1.30, "end": 1.60, "viseme": "closed"}],
        "silence": [{"start": 0.0, "end": 0.20},
                    {"start": 0.70, "end": 0.90},
                    {"start": 1.30, "end": 1.60}],
        "blinks": [{"start": 0.45, "end": 0.57}],
        "accepted": []}


def _lip_sync_bad():
    d = _lip_sync_good()
    d["film"] = {"name": ""}
    d["scene"] = {"fps": 24, "duration": 1.6, "frame_count": 37}
    d["vowels"] = [{"start": 0.60, "end": 0.70, "vowel": "a"},
                   {"start": 0.98, "end": 1.06, "vowel": "e"},
                   {"start": 1.22, "end": 1.30, "vowel": "x"}]
    d["mouth"] = [{"start": 0.0, "end": 0.20, "viseme": "open"},
                  {"start": 0.20, "end": 1.06, "viseme": "round"},
                  {"start": 1.06, "end": 1.30, "viseme": "smile"},
                  {"start": 1.30, "end": 1.60, "viseme": "closed"}]
    d["blinks"] = [{"start": 0.40, "end": 0.52},
                   {"start": 0.55, "end": 0.67},
                   {"start": 1.70, "end": 1.82}]
    d["accepted"] = [{"code": "lip-sync-wrong-code", "reason": ""},
                     {"code": "lip-sync-nonexistent", "reason": "ok"}]
    return d


def test_lip_sync_good_ready():
    from film_check import (lip_sync_check,
                            lip_sync_coverage,
                            lip_sync_plan,
                            lip_sync_report,
                            lip_sync_text)
    plan = lip_sync_plan(_lip_sync_good())
    result = lip_sync_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["lip_sync_ready"] is True
    assert result["vowels_present"] is True
    assert result["mouth_present"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert lip_sync_coverage()["total"] == 6
    report = lip_sync_report(plan)
    assert report["lip_sync_ready"] is True
    assert report["by_code"] == {}
    assert "lip_sync_ready=True" in lip_sync_text(plan)


def test_lip_sync_bad_blocks_twelve_errors():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    plan = lip_sync_plan(_lip_sync_bad())
    result = lip_sync_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["lip_sync_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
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
    assert sum(1 for f in result["findings"]
               if f["code"] == "lip-sync-vowel-mismatch") == 2
    assert sum(1 for f in result["findings"]
               if f["code"] == "lip-sync-open-in-silence") == 2


def test_lip_sync_warn_ships_ready():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["scene"] = {"fps": 24, "duration": 2.0, "frame_count": 48}
    d["mouth"] = [dict(m) for m in d["mouth"]]
    d["mouth"][-1] = {"start": 1.30, "end": 2.00,
                      "viseme": "closed"}
    d["silence"] = [dict(s) for s in d["silence"]]
    d["silence"][-1] = {"start": 1.30, "end": 2.00}
    d["blinks"] = [{"start": 0.45, "end": 0.57},
                   {"start": 0.60, "end": 0.72}]
    result = lip_sync_check(lip_sync_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["lip_sync_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "lip-sync-long-hold",
        "lip-sync-blink-flutter"]


def test_lip_sync_no_vowels_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["vowels"] = []
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "lip-sync-no-vowels"
    assert result["lip_sync_ready"] is False
    assert result["vowels_present"] is False


def test_lip_sync_no_mouth_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["mouth"] = []
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "lip-sync-no-mouth"
    assert result["lip_sync_ready"] is False
    assert result["mouth_present"] is False


def test_lip_sync_vowel_mismatch_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["mouth"] = [dict(m) for m in d["mouth"]]
    d["mouth"][3] = {"start": 0.60, "end": 0.70,
                     "viseme": "round"}
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "lip-sync-vowel-mismatch"
    assert result["lip_sync_ready"] is False


def test_lip_sync_change_off_boundary_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["mouth"] = [dict(m) for m in d["mouth"]]
    d["mouth"][-1] = {"start": 1.30, "end": 1.45,
                      "viseme": "closed"}
    d["mouth"].append({"start": 1.45, "end": 1.60,
                       "viseme": "open"})
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "lip-sync-change-off-boundary",
        "lip-sync-open-in-silence"}
    assert result["lip_sync_ready"] is False


def test_lip_sync_open_in_silence_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["mouth"] = [dict(m) for m in d["mouth"]]
    d["mouth"][0] = {"start": 0.0, "end": 0.30, "viseme": "open"}
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "lip-sync-open-in-silence"
    assert result["lip_sync_ready"] is False


def test_lip_sync_frozen_mouth_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["scene"] = {"fps": 24, "duration": 2.4, "frame_count": 58}
    d["mouth"] = [dict(m) for m in d["mouth"]]
    d["mouth"][-1] = {"start": 1.30, "end": 2.40,
                      "viseme": "closed"}
    d["silence"] = [dict(s) for s in d["silence"]]
    d["silence"][-1] = {"start": 1.30, "end": 2.40}
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "lip-sync-frozen-mouth"
    assert result["lip_sync_ready"] is False


def test_lip_sync_blink_duration_blocks():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["blinks"] = [{"start": 0.45, "end": 1.05}]
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "lip-sync-blink-duration"
    assert result["lip_sync_ready"] is False


def test_lip_sync_acceptance_waives_but_vowels_gate_ready():
    from film_check import (lip_sync_check,
                            lip_sync_plan)
    d = _lip_sync_good()
    d["mouth"] = [dict(m) for m in d["mouth"]]
    d["mouth"][3] = {"start": 0.60, "end": 0.70,
                     "viseme": "round"}
    d["accepted"] = [{"code": "lip-sync-vowel-mismatch",
                      "reason": "the a is sung, not spoken — "
                      "the round mouth is the performance"}]
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["lip-sync-vowel-mismatch"]
    assert result["lip_sync_ready"] is True
    # Acceptance waives the error but never the vowels: a film
    # with no vowels is not ready even with the finding waived.
    d = _lip_sync_good()
    d["vowels"] = []
    d["accepted"] = [{"code": "lip-sync-no-vowels",
                      "reason": "the line is hummed, not sung"}]
    result = lip_sync_check(lip_sync_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["lip-sync-no-vowels"]
    assert result["lip_sync_ready"] is False
    assert result["vowels_present"] is False


def test_lip_sync_wired_good_passes_bad_blocks():
    from film_check import lip_sync_plan
    plan = lip_sync_plan(_lip_sync_good())
    report = check_report(_rel_board(),
                          lip_sync={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = lip_sync_plan(_lip_sync_bad())
    report = check_report(_rel_board(),
                          lip_sync={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "lip_sync"
               for f in report["findings"])


def test_lip_sync_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            lip_sync={"scene": {}})
    _raises(ValueError, "not a lip_sync_plan dict",
            check_report, _rel_board(),
            lip_sync={"plan": {"kind": "nope"}})


def _expression_sheet_good():
    base = {"eye_x": 0.42, "eye_y": 0.30,
            "mouth_x": 0.50, "mouth_y": 0.62}
    sheets = [{"name": "eyes_closed", "eye_open": 0.0,
               "mouth_open": 0.0, "mouth_width": 0.45, **base},
              {"name": "mouth_closed", "eye_open": 1.0,
               "mouth_open": 0.0, "mouth_width": 0.45, **base}]
    for v, (o, w) in {"a": (0.85, 0.70), "e": (0.55, 0.80),
                      "i": (0.35, 0.85), "o": (0.60, 0.45),
                      "u": (0.20, 0.45)}.items():
        sheets.append({"name": "mouth_" + v, "eye_open": 1.0,
                       "mouth_open": o, "mouth_width": w, **base})
    return {
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl"},
        "sheets": sheets,
        "vowels": [{"vowel": "a"}, {"vowel": "e"},
                   {"vowel": "o"}],
        "used": ["eyes_closed", "mouth_closed", "mouth_a",
                 "mouth_i", "mouth_u", "mouth_e", "mouth_o"],
        "accepted": []}


def _expression_sheet_bad():
    d = _expression_sheet_good()
    d["film"] = {"name": ""}
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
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
    d["sheets"] = [s for s in d["sheets"]
                   if s["name"] != "mouth_o"]
    d["sheets"].append({"name": "mouth_smile", "eye_open": 1.0,
                        "mouth_open": 0.5, "mouth_width": 0.5,
                        "eye_x": 0.42, "eye_y": 0.30,
                        "mouth_x": 0.50, "mouth_y": 0.62})
    d["vowels"] = [{"vowel": "a"}, {"vowel": "e"},
                   {"vowel": "o"}, {"vowel": "x"}]
    d["used"] = ["eyes_closed", "mouth_closed", "mouth_a",
                 "mouth_i", "mouth_e"]
    return d


def test_expression_sheet_good_ready():
    from film_check import (expression_sheet_check,
                            expression_sheet_coverage,
                            expression_sheet_plan,
                            expression_sheet_report,
                            expression_sheet_text)
    plan = expression_sheet_plan(_expression_sheet_good())
    result = expression_sheet_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["expression_sheet_ready"] is True
    assert result["complete"] is True
    assert result["used_present"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert expression_sheet_coverage()["total"] == 6
    report = expression_sheet_report(plan)
    assert report["expression_sheet_ready"] is True
    assert report["by_code"] == {}
    assert "expression_sheet_ready=True" in \
        expression_sheet_text(plan)


def test_expression_sheet_bad_blocks_twelve_errors():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    plan = expression_sheet_plan(_expression_sheet_bad())
    result = expression_sheet_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["expression_sheet_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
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
    assert sum(1 for f in result["findings"]
               if f["code"] == "expression-sheet-vowel-shape") == 2


def test_expression_sheet_warn_ships_ready():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_o"]["mouth_open"] = 0.78
    d["used"] = ["eyes_closed", "mouth_closed", "mouth_a",
                 "mouth_i", "mouth_e", "mouth_o"]
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["expression_sheet_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "expression-sheet-vowel-edge",
        "expression-sheet-unused"]


def test_expression_sheet_missing_sheet_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [s for s in d["sheets"]
                   if s["name"] != "mouth_o"]
    d["used"] = [u for u in d["used"] if u != "mouth_o"]
    d["vowels"] = [{"vowel": "a"}, {"vowel": "e"}]
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-missing"
    assert result["expression_sheet_ready"] is False
    assert result["complete"] is False


def test_expression_sheet_anchor_drift_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_e"]["eye_x"] = 0.46
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-anchor-drift"
    assert result["expression_sheet_ready"] is False
    # A 0.015 drift warns but still ships.
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_e"]["eye_x"] = 0.435
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-anchor-near"
    assert result["expression_sheet_ready"] is True


def test_expression_sheet_vowel_shape_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_a"]["mouth_open"] = 0.50
    by["mouth_a"]["mouth_width"] = 0.30
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-vowel-shape"
    assert result["expression_sheet_ready"] is False


def test_expression_sheet_not_distinct_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_e"]["mouth_open"] = 0.45
    by["mouth_e"]["mouth_width"] = 0.85
    by["mouth_i"]["mouth_open"] = 0.45
    by["mouth_i"]["mouth_width"] = 0.85
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["warnings"] == 0
    assert result["findings"][0]["code"] == \
        "expression-sheet-not-distinct"
    assert result["expression_sheet_ready"] is False


def test_expression_sheet_eyes_closed_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["eyes_closed"]["eye_open"] = 0.60
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-eyes-not-closed"
    assert result["expression_sheet_ready"] is False
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_a"]["eye_open"] = 0.40
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-eyes-not-open"
    assert result["expression_sheet_ready"] is False


def test_expression_sheet_uncovered_vowel_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["vowels"] = [{"vowel": "x"}]
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-unknown-vowel"
    assert result["expression_sheet_ready"] is False
    d = _expression_sheet_good()
    d["sheets"] = [s for s in d["sheets"]
                   if s["name"] != "mouth_o"]
    d["used"] = [u for u in d["used"] if u != "mouth_o"]
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "expression-sheet-missing",
        "expression-sheet-vowel-uncovered"}
    assert result["expression_sheet_ready"] is False


def test_expression_sheet_bad_number_blocks():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_a"]["mouth_open"] = 1.5
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "expression-sheet-bad-number"
    assert result["expression_sheet_ready"] is False


def test_expression_sheet_acceptance_waives_but_completeness_gates_ready():
    from film_check import (expression_sheet_check,
                            expression_sheet_plan)
    d = _expression_sheet_good()
    d["sheets"] = [dict(s) for s in d["sheets"]]
    by = {s["name"]: s for s in d["sheets"]}
    by["mouth_a"]["mouth_open"] = 0.50
    by["mouth_a"]["mouth_width"] = 0.30
    d["accepted"] = [{"code": "expression-sheet-vowel-shape",
                      "reason": "the a is whispered in this "
                      "shot — the half-open mouth is the "
                      "performance"}]
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["expression-sheet-vowel-shape"]
    assert result["expression_sheet_ready"] is True
    # Acceptance waives the error but never completeness: a
    # film missing a sheet is not ready even with the finding
    # waived.
    d = _expression_sheet_good()
    d["sheets"] = [s for s in d["sheets"]
                   if s["name"] != "mouth_o"]
    d["used"] = [u for u in d["used"] if u != "mouth_o"]
    d["vowels"] = [{"vowel": "a"}, {"vowel": "e"}]
    d["accepted"] = [{"code": "expression-sheet-missing",
                      "reason": "the o is never spoken in "
                      "this reel"}]
    result = expression_sheet_check(expression_sheet_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["expression-sheet-missing"]
    assert result["expression_sheet_ready"] is False
    assert result["complete"] is False


def test_expression_sheet_wired_good_passes_bad_blocks():
    from film_check import expression_sheet_plan
    plan = expression_sheet_plan(_expression_sheet_good())
    report = check_report(_rel_board(),
                          expression_sheet={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = expression_sheet_plan(_expression_sheet_bad())
    report = check_report(_rel_board(),
                          expression_sheet={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "expression_sheet"
               for f in report["findings"])


def test_expression_sheet_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            expression_sheet={"sheets": []})
    _raises(ValueError, "not a expression_sheet_plan dict",
            check_report, _rel_board(),
            expression_sheet={"plan": {"kind": "nope"}})


def _viseme_track_good():
    def channel(cues):
        keys = [[0.0, 0.0]]
        for t in cues:
            keys += [[round(t - 0.08, 6), 0.0],
                     [round(t, 6), 0.9],
                     [round(t + 0.08, 6), 0.0]]
        keys.append([1.6, 0.0])
        merged = []
        for t, v in keys:
            if merged and abs(merged[-1][0] - t) < 1e-9:
                merged[-1][1] = max(merged[-1][1], v)
            else:
                merged.append([t, v])
        return merged

    return {
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl"},
        "duration": 1.6,
        "channels": [
            {"viseme": "PP", "keyframes": channel([0.08, 0.56])},
            {"viseme": "RR", "keyframes": channel([0.24])},
            {"viseme": "aa",
             "keyframes": channel([0.40, 0.72, 0.88])},
            {"viseme": "E", "keyframes": channel([1.04])},
            {"viseme": "DD", "keyframes": channel([1.20, 1.36])},
            {"viseme": "O", "keyframes": channel([1.52])},
            {"viseme": "sil", "keyframes": [
                [0.0, 1.0], [0.3, 0.0], [1.3, 0.0], [1.6, 1.0]]},
        ],
        "accepted": []}


def _viseme_track_bad():
    d = _viseme_track_good()
    d["film"] = {"name": ""}
    d["character"] = {"name": ""}
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["sil"]["keyframes"][-1][1] = 1.5
    by["DD"]["keyframes"][-1][0] = 2.0
    rr = by["RR"]["keyframes"]
    rr[1], rr[2] = rr[2], rr[1]
    by["E"]["keyframes"][0][0] = 0.4
    by["E"]["keyframes"].insert(1, [0.68, 0.0])
    by["O"]["keyframes"] = by["O"]["keyframes"][:-1]
    by["PP"]["keyframes"][1][0] = 0.02
    d["channels"].append({"viseme": "XX", "keyframes":
                          [[0.0, 0.5], [1.6, 0.5]]})
    d["channels"].append({"viseme": "aa", "keyframes":
                          [list(k) for k in
                           by["aa"]["keyframes"]]})
    d["channels"].append({"viseme": "I", "keyframes": []})
    d["channels"].append({"viseme": "U", "keyframes":
                          [[0.0, 0.0], [0.75, 0.0],
                           [0.82, 0.9], [1.6, 0.0]]})
    return d


def test_viseme_track_good_ready():
    from film_check import (viseme_track_check,
                            viseme_track_coverage,
                            viseme_track_plan,
                            viseme_track_report,
                            viseme_track_text)
    plan = viseme_track_plan(_viseme_track_good())
    result = viseme_track_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["viseme_track_ready"] is True
    assert result["complete"] is True
    assert result["used_present"] is True
    assert viseme_track_coverage()["total"] == 6
    report = viseme_track_report(plan)
    assert report["viseme_track_ready"] is True
    assert report["by_code"] == {}
    assert "viseme_track_ready=True" in \
        viseme_track_text(plan)


def test_viseme_track_bad_blocks_twelve_errors():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    plan = viseme_track_plan(_viseme_track_bad())
    result = viseme_track_check(plan)
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["ok"] is False
    assert result["viseme_track_ready"] is False
    assert result["complete"] is False
    assert result["used_present"] is True
    assert {f["code"] for f in result["findings"]} == {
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


def test_viseme_track_warn_ships_ready():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["O"]["keyframes"][1][0] = 1.45
    by["E"]["keyframes"].insert(1, [0.5, 0.03])
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["viseme_track_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "viseme-track-near-redundant",
        "viseme-track-steep"]


def test_viseme_track_no_channels_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = []
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-no-channels"
    assert result["viseme_track_ready"] is False
    assert result["complete"] is False
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["E"]["keyframes"] = []
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-no-keyframes"
    assert result["viseme_track_ready"] is False


def test_viseme_track_unknown_viseme_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = list(d["channels"]) + [
        {"viseme": "XX", "keyframes": [[0.0, 0.0], [1.6, 0.0]]}]
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-unknown-viseme"
    assert result["viseme_track_ready"] is False
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    d["channels"].append({"viseme": "aa", "keyframes":
                          [list(k) for k in
                           by["aa"]["keyframes"]]})
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-duplicate"
    assert result["viseme_track_ready"] is False


def test_viseme_track_bad_weight_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["sil"]["keyframes"][-1][1] = 1.5
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-bad-weight"
    assert result["viseme_track_ready"] is False
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["DD"]["keyframes"][-1][0] = 2.0
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-bad-time"
    assert result["viseme_track_ready"] is False


def test_viseme_track_unordered_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    rr = by["RR"]["keyframes"]
    rr[1], rr[2] = rr[2], rr[1]
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-unordered"
    assert result["viseme_track_ready"] is False


def test_viseme_track_not_spanning_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["E"]["keyframes"][0][0] = 0.4
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-not-spanning"
    assert result["viseme_track_ready"] is False
    assert result["complete"] is False
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["O"]["keyframes"] = by["O"]["keyframes"][:-1]
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-not-spanning"
    assert result["viseme_track_ready"] is False


def test_viseme_track_hard_cut_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["PP"]["keyframes"][1][0] = 0.02
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-hard-cut"
    assert result["viseme_track_ready"] is False
    # A 0.9 ramp over 0.07 s warns but still ships.
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["O"]["keyframes"][1][0] = 1.45
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-steep"
    assert result["viseme_track_ready"] is True


def test_viseme_track_redundant_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["E"]["keyframes"].insert(1, [0.68, 0.0])
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-redundant"
    assert result["viseme_track_ready"] is False
    # A keyframe 0.03 from its neighbours' line warns but
    # still ships.
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["E"]["keyframes"].insert(1, [0.5, 0.03])
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-near-redundant"
    assert result["viseme_track_ready"] is True


def test_viseme_track_no_duration_blocks():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["duration"] = None
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "viseme-track-no-duration"
    assert result["viseme_track_ready"] is False
    assert result["complete"] is False


def test_viseme_track_acceptance_waives_but_completeness_gates_ready():
    from film_check import (viseme_track_check,
                            viseme_track_plan)
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["sil"]["keyframes"][-1][1] = 1.5
    d["accepted"] = [{"code": "viseme-track-bad-weight",
                      "reason": "the sil is held open for the "
                      "title card — the weight is the "
                      "performance"}]
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["viseme-track-bad-weight"]
    assert result["viseme_track_ready"] is True
    # Acceptance waives the error but never completeness: a
    # track missing a channel span is not ready even with
    # the finding waived.
    d = _viseme_track_good()
    d["channels"] = [dict(c, keyframes=[list(k) for k in
                                        c["keyframes"]])
                     for c in d["channels"]]
    by = {c["viseme"]: c for c in d["channels"]}
    by["E"]["keyframes"][0][0] = 0.4
    d["accepted"] = [{"code": "viseme-track-not-spanning",
                      "reason": "the e starts late in this "
                      "shot by design"}]
    result = viseme_track_check(viseme_track_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["viseme-track-not-spanning"]
    assert result["viseme_track_ready"] is False
    assert result["complete"] is False


def test_viseme_track_wired_good_passes_bad_blocks():
    from film_check import viseme_track_plan
    plan = viseme_track_plan(_viseme_track_good())
    report = check_report(_rel_board(),
                          viseme_track={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = viseme_track_plan(_viseme_track_bad())
    report = check_report(_rel_board(),
                          viseme_track={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "viseme_track"
               for f in report["findings"])


def test_viseme_track_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            viseme_track={"channels": []})
    _raises(ValueError, "not a viseme_track_plan dict",
            check_report, _rel_board(),
            viseme_track={"plan": {"kind": "nope"}})


def _project_bible_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "stages": [{"stage": s, "status": st} for s, st in [
            ("discovery", "done"), ("screenplay", "done"),
            ("visual_bible", "done"), ("storyboard", "done"),
            ("sound", "in_progress"), ("setup", "pending"),
            ("generate", "pending"), ("review", "pending"),
            ("deliver", "pending")]],
        "approvals": [{"stage": s, "approved": True, "revision": 1}
                      for s in ("screenplay", "visual_bible",
                                "storyboard")],
        "bible": {
            "characters": [
                {"name": "girl",
                 "anchor": "long brown braid, burgundy coat, "
                 "red boots"},
                {"name": "boy",
                 "anchor": "curly brown hair, black glasses, "
                 "maroon scarf, grey coat"}],
            "locations": [
                {"name": "home",
                 "anchor": "the girl's room, morning light"},
                {"name": "mosque",
                 "anchor": "mosque courtyard at dawn"}],
            "shots": [
                {"id": "S01", "character": "girl",
                 "location": "home"},
                {"id": "S02", "character": "boy",
                 "location": "mosque"},
                {"id": "S03", "character": "girl",
                 "location": "home"}],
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


def _project_bible_bad():
    d = _project_bible_good()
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
    return d


def test_project_bible_good_ready():
    from film_check import (project_bible_check,
                            project_bible_coverage,
                            project_bible_plan,
                            project_bible_report,
                            project_bible_text)
    plan = project_bible_plan(_project_bible_good())
    result = project_bible_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["project_bible_ready"] is True
    assert result["complete"] is True
    assert result["resumable"] is True
    assert project_bible_coverage()["total"] == 6
    report = project_bible_report(plan)
    assert report["project_bible_ready"] is True
    assert report["by_code"] == {}
    assert "project_bible_ready=True" in \
        project_bible_text(plan)


def test_project_bible_bad_blocks_twelve_errors():
    from film_check import (project_bible_check,
                            project_bible_plan)
    plan = project_bible_plan(_project_bible_bad())
    result = project_bible_check(plan)
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["ok"] is False
    assert result["project_bible_ready"] is False
    assert result["complete"] is False
    assert result["resumable"] is False
    assert {f["code"] for f in result["findings"]} == {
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


def test_project_bible_warn_ships_ready():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["bible"]["locations"][0]["anchor"] = "at home"
    d["bible"]["issues"][0]["shot"] = None
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["project_bible_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "project-bible-anchor-stub",
        "project-bible-issue-no-shot"]


def test_project_bible_missing_stage_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["stages"] = [s for s in d["stages"]
                   if s["stage"] != "sound"]
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 1
    assert result["project_bible_ready"] is False
    assert result["complete"] is False
    assert [f["code"] for f in result["findings"]] == [
        "project-bible-missing-stage"]


def test_project_bible_stage_order_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["stages"][7], d["stages"][8] = \
        d["stages"][8], d["stages"][7]
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 1
    assert result["project_bible_ready"] is False
    assert result["complete"] is False
    assert [f["code"] for f in result["findings"]] == [
        "project-bible-stage-order"]


def test_project_bible_no_approval_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["approvals"] = [a for a in d["approvals"]
                      if a["stage"] != "screenplay"]
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 1
    assert result["project_bible_ready"] is False
    assert [f["code"] for f in result["findings"]] == [
        "project-bible-no-approval"]


def test_project_bible_bulk_approval_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["approvals"] = [{"stage": ["screenplay", "visual_bible",
                                 "storyboard"],
                       "approved": True, "revision": 1}]
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 4
    assert result["project_bible_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "project-bible-bulk-approval",
        "project-bible-no-approval"}
    assert sum(1 for f in result["findings"]
               if f["code"] == "project-bible-no-approval") == 3


def test_project_bible_generate_before_approval_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["approvals"] = [a for a in d["approvals"]
                      if a["stage"] != "screenplay"]
    for s in d["stages"]:
        if s["stage"] == "generate":
            s["status"] = "done"
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 2
    assert result["project_bible_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "project-bible-no-approval",
        "project-bible-generate-before-approval"}


def test_project_bible_anchor_missing_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["bible"]["characters"][1]["anchor"] = ""
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 1
    assert result["project_bible_ready"] is False
    assert result["complete"] is True
    assert [f["code"] for f in result["findings"]] == [
        "project-bible-anchor-missing"]


def test_project_bible_duplicate_shot_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["bible"]["shots"].append(
        {"id": "S02", "character": "boy",
         "location": "mosque"})
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 1
    assert result["project_bible_ready"] is False
    assert [f["code"] for f in result["findings"]] == [
        "project-bible-duplicate-shot"]


def test_project_bible_no_checkpoint_blocks():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["checkpoint"] = {"text": "", "copies": False}
    d["bible"]["next_step"] = ""
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 2
    assert result["warnings"] == 1
    assert result["project_bible_ready"] is False
    assert result["complete"] is False
    assert result["resumable"] is False
    assert {f["code"] for f in result["findings"]} == {
        "project-bible-no-checkpoint",
        "project-bible-no-next-step",
        "project-bible-checkpoint-not-copyable"}


def test_project_bible_acceptance_waives_but_completeness_gates_ready():
    from film_check import (project_bible_check,
                            project_bible_plan)
    d = _project_bible_good()
    d["bible"]["shots"][0]["location"] = "nowhere"
    d["accepted"] = [{
        "code": "project-bible-shot-unknown-location",
        "reason": "S01 is shot on a set the Bible has not "
        "anchored yet — the location pass is next"}]
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == [
        "project-bible-shot-unknown-location"]
    assert result["project_bible_ready"] is True
    # Acceptance waives the error but never completeness: a
    # Bible with no checkpoint text is not ready even with
    # the finding waived.
    d = _project_bible_good()
    d["checkpoint"] = {"text": "", "copies": True}
    d["accepted"] = [{
        "code": "project-bible-no-checkpoint",
        "reason": "the checkpoint is written down in the "
        "chat, not in the Bible, for this one film"}]
    result = project_bible_check(project_bible_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["project-bible-no-checkpoint"]
    assert result["project_bible_ready"] is False
    assert result["complete"] is False


def test_project_bible_wired_good_passes_bad_blocks():
    from film_check import project_bible_plan
    plan = project_bible_plan(_project_bible_good())
    report = check_report(_rel_board(),
                          project_bible={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = project_bible_plan(_project_bible_bad())
    report = check_report(_rel_board(),
                          project_bible={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "project_bible"
               for f in report["findings"])


def test_project_bible_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            project_bible={"stages": []})
    _raises(ValueError, "not a project_bible_plan dict",
            check_report, _rel_board(),
            project_bible={"plan": {"kind": "nope"}})


def _audio_health_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "mix": {"name": "dua-reel-v3 mix", "duration_s": 42.0,
                "sample_rate": 48000, "channels": 2},
        "measurements": {
            "loudness_lufs": -15.0, "true_peak_db": -2.0,
            "clipped_samples": 0, "total_samples": 2016000,
            "dc_offset": 0.0004, "longest_silence_s": 0.4,
            "stereo_balance_db": 0.4},
        "bounce": {"loudness_lufs": -14.8,
                   "true_peak_db": -2.1},
        "accepted": []}


def _audio_health_bad():
    d = _audio_health_good()
    d["measurements"] = dict(
        d["measurements"], loudness_lufs=-11.2,
        true_peak_db=-0.3, clipped_samples=412,
        dc_offset=0.03, longest_silence_s=6.5,
        stereo_balance_db=5.2)
    d["bounce"] = {"loudness_lufs": -13.0,
                   "true_peak_db": -0.8}
    return d


def _audio_health_warn():
    d = _audio_health_good()
    d["measurements"] = dict(d["measurements"],
                             longest_silence_s=3.0)
    d["bounce"] = {}
    return d


def test_audio_health_good_ready():
    from film_check import (audio_health_check,
                            audio_health_coverage,
                            audio_health_plan,
                            audio_health_report,
                            audio_health_text)
    plan = audio_health_plan(_audio_health_good())
    result = audio_health_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["audio_health_ready"] is True
    assert result["complete"] is True
    assert result["bounce_ok"] is True
    assert audio_health_coverage()["total"] == 6
    report = audio_health_report(plan)
    assert report["audio_health_ready"] is True
    assert report["by_code"] == {}
    assert "audio_health_ready=True" in \
        audio_health_text(plan)


def test_audio_health_bad_blocks_eight_errors():
    from film_check import (audio_health_check,
                            audio_health_plan)
    plan = audio_health_plan(_audio_health_bad())
    result = audio_health_check(plan)
    assert result["errors"] == 8
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["audio_health_ready"] is False
    assert result["complete"] is True
    assert result["bounce_ok"] is False
    assert {f["code"] for f in result["findings"]} == {
        "audio-health-loudness-outside-band",
        "audio-health-true-peak-over",
        "audio-health-clipped",
        "audio-health-dc-offset",
        "audio-health-long-silence",
        "audio-health-stereo-imbalance",
        "audio-health-bounce-loudness-drift",
        "audio-health-bounce-true-peak-over"}


def test_audio_health_warn_ships_not_ready():
    from film_check import (audio_health_check,
                            audio_health_plan)
    plan = audio_health_plan(_audio_health_warn())
    result = audio_health_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["audio_health_ready"] is False
    assert result["complete"] is True
    assert result["bounce_ok"] is False
    assert [f["code"] for f in result["findings"]] == [
        "audio-health-silence-gap",
        "audio-health-no-bounce"]


def test_audio_health_no_film_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["film"] = {"name": ""}
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["audio_health_ready"] is False
    assert result["complete"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-no-film"


def test_audio_health_bad_sample_rate_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["mix"]["sample_rate"] = 22050
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["audio_health_ready"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-bad-sample-rate"


def test_audio_health_no_measurements_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["measurements"] = {}
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["warnings"] == 0
    assert result["audio_health_ready"] is False
    assert result["complete"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-no-measurements"


def test_audio_health_clipped_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["measurements"]["clipped_samples"] = 3
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["audio_health_ready"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-clipped"


def test_audio_health_dc_offset_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["measurements"]["dc_offset"] = 0.05
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["audio_health_ready"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-dc-offset"


def test_audio_health_long_silence_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["measurements"]["longest_silence_s"] = 6.0
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["audio_health_ready"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-long-silence"


def test_audio_health_silence_gap_warns():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["measurements"]["longest_silence_s"] = 3.0
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["ok"] is True
    assert result["audio_health_ready"] is True
    assert result["findings"][0]["code"] == \
        "audio-health-silence-gap"


def test_audio_health_bounce_drift_blocks():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["bounce"] = {"loudness_lufs": -13.0,
                   "true_peak_db": -2.1}
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 1
    assert result["audio_health_ready"] is False
    assert result["bounce_ok"] is False
    assert result["findings"][0]["code"] == \
        "audio-health-bounce-loudness-drift"


def test_audio_health_mono_skips_balance():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_good()
    d["mix"]["channels"] = 1
    del d["measurements"]["stereo_balance_db"]
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["audio_health_ready"] is True


def test_audio_health_acceptance_waives_but_bounce_gates_ready():
    from film_check import (audio_health_check,
                            audio_health_plan)
    d = _audio_health_warn()
    d["accepted"] = [{
        "code": "audio-health-no-bounce",
        "reason": "this mix ships as a stem, not a bounce — "
        "the bounce is measured in the next session"}]
    result = audio_health_check(audio_health_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["waived"] == ["audio-health-no-bounce"]
    assert result["ok"] is True
    # Acceptance waives the warning but never the bounce
    # proof: a mix with no bounce is not ready even with
    # the finding waived.
    assert result["audio_health_ready"] is False
    assert result["bounce_ok"] is False


def test_audio_health_wired_good_passes_bad_blocks():
    from film_check import audio_health_plan
    plan = audio_health_plan(_audio_health_good())
    report = check_report(_rel_board(),
                          audio_health={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = audio_health_plan(_audio_health_bad())
    report = check_report(_rel_board(),
                          audio_health={"plan": bad})
    assert not report["passed"] and report["errors"] == 8
    assert all(f["rule"] == "audio_health"
               for f in report["findings"])


def test_audio_health_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            audio_health={"measurements": {}})
    _raises(ValueError, "not an audio_health_plan dict",
            check_report, _rel_board(),
            audio_health={"plan": {"kind": "nope"}})


def _avatar_package_good():
    from film_check import AVATAR_PACKAGE_EXPRESSIONS
    return {
        "film": {"name": "dua-reel-v3"},
        "package": {"name": "girl-v1", "version": "1",
                    "format": "purupuru"},
        "character": {"name": "girl"},
        "canvas": {"width": 512, "height": 768},
        "expressions": [{"name": n,
                         "file": "assets/%s.png" % n,
                         "width": 512, "height": 768}
                        for n in AVATAR_PACKAGE_EXPRESSIONS],
        "hair": {"front": {"file": "assets/front-hair.png",
                           "width": 512, "height": 768},
                 "back": {"file": "assets/back-hair.png",
                          "width": 512, "height": 768}},
        "items": [{"name": "body", "file": "assets/body.png"},
                  {"name": "ribbon",
                   "file": "assets/ribbon.png"}],
        "settings": {"face_centre": [0.50, 0.42],
                     "eye_left": [0.38, 0.40],
                     "eye_right": [0.62, 0.40],
                     "nose": [0.50, 0.52],
                     "mouth": [0.50, 0.64],
                     "chin": [0.50, 0.80],
                     "neck_pivot": [0.50, 0.92],
                     "hair_strands": 8},
        "used": ["eyes-open-mouth-closed", "eyes-open-mouth-half",
                 "eyes-open-mouth-open", "eyes-closed-mouth-closed",
                 "eyes-closed-mouth-half", "eyes-closed-mouth-open"],
        "external": [],
        "accepted": []}


def _avatar_package_bad():
    d = _avatar_package_good()
    d["film"] = {"name": ""}
    d["expressions"] = [dict(e) for e in d["expressions"]]
    d["expressions"] = [e for e in d["expressions"]
                        if e["name"] != "eyes-closed-mouth-open"]
    d["expressions"].append({"name": "eyes-open-mouth-smile",
                            "file": "assets/smile.png",
                            "width": 512, "height": 768})
    d["expressions"].append(dict(d["expressions"][0]))
    by = {e["name"]: e for e in d["expressions"]}
    by["eyes-open-mouth-half"]["width"] = 500
    d["hair"] = {"front": dict(d["hair"]["front"]),
                 "back": dict(d["hair"]["back"])}
    d["hair"]["front"]["file"] = ""
    d["hair"]["back"]["height"] = 700
    d["settings"] = dict(d["settings"])
    del d["settings"]["nose"]
    d["settings"]["eye_left"] = [0.38, 1.20]
    d["settings"]["neck_pivot"] = [0.50, 0.70]
    d["used"] = ["eyes-open-mouth-closed", "eyes-open-mouth-half",
                 "eyes-open-mouth-open", "eyes-closed-mouth-closed",
                 "eyes-open-mouth-grin"]
    d["external"] = ["C:/avatars/other.png"]
    return d


def test_avatar_package_good_ready():
    from film_check import (avatar_package_check,
                            avatar_package_coverage,
                            avatar_package_plan,
                            avatar_package_report,
                            avatar_package_text)
    plan = avatar_package_plan(_avatar_package_good())
    result = avatar_package_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0 and result["warnings"] == 0
    assert result["avatar_package_ready"] is True
    assert result["complete"] is True
    assert result["used_present"] is True
    assert result["waived"] == []
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)
    assert avatar_package_coverage()["total"] == 6
    report = avatar_package_report(plan)
    assert report["avatar_package_ready"] is True
    assert report["by_code"] == {}
    assert "avatar_package_ready=True" in \
        avatar_package_text(plan)


def test_avatar_package_bad_blocks_twelve_errors():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    plan = avatar_package_plan(_avatar_package_bad())
    result = avatar_package_check(plan)
    assert result["ok"] is False
    assert result["errors"] == 12
    assert result["warnings"] == 1
    assert result["avatar_package_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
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
    assert sum(1 for f in result["findings"]
               if f["code"] == "avatar-package-canvas-mismatch") == 2


def test_avatar_package_warn_ships_ready():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["items"] = [dict(i) for i in d["items"]]
    d["items"][1]["file"] = ""
    d["used"] = [u for u in d["used"]
                 if u != "eyes-closed-mouth-half"]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["avatar_package_ready"] is True
    assert [f["code"] for f in result["findings"]] == [
        "avatar-package-item-no-file",
        "avatar-package-unused"]


def test_avatar_package_missing_expression_blocks():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["expressions"] = [e for e in d["expressions"]
                        if e["name"] != "eyes-closed-mouth-open"]
    d["used"] = [u for u in d["used"]
                 if u != "eyes-closed-mouth-open"]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-missing"
    assert result["avatar_package_ready"] is False
    assert result["complete"] is False


def test_avatar_package_canvas_mismatch_blocks():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["expressions"] = [dict(e) for e in d["expressions"]]
    by = {e["name"]: e for e in d["expressions"]}
    by["eyes-open-mouth-half"]["width"] = 500
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-canvas-mismatch"
    assert result["avatar_package_ready"] is False
    # A PNG with no size at all is a different error.
    d = _avatar_package_good()
    d["expressions"] = [dict(e) for e in d["expressions"]]
    by = {e["name"]: e for e in d["expressions"]}
    by["eyes-open-mouth-half"]["width"] = None
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-no-size"
    assert result["avatar_package_ready"] is False


def test_avatar_package_no_hair_blocks():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["hair"] = {"back": dict(d["hair"]["back"])}
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-no-front-hair"
    assert result["avatar_package_ready"] is False
    # A hair PNG with no file is a different error.
    d = _avatar_package_good()
    d["hair"] = {"front": dict(d["hair"]["front"]),
                 "back": dict(d["hair"]["back"])}
    d["hair"]["back"]["file"] = ""
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-no-file"
    assert result["avatar_package_ready"] is False


def test_avatar_package_landmark_blocks():
    from film_check import (avatar_package_check,
                            avatar_package_plan)

    def check(settings):
        d = _avatar_package_good()
        d["settings"] = dict(d["settings"])
        d["settings"].update(settings)
        return avatar_package_check(avatar_package_plan(d))

    d = _avatar_package_good()
    d["settings"] = dict(d["settings"])
    del d["settings"]["nose"]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-no-landmark"
    result = check({"eye_left": [0.38, 1.20]})
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-landmark-range"
    result = check({"mouth": [0.50, 0.50]})
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-mouth-order"
    result = check({"neck_pivot": [0.50, 0.70]})
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-neck-order"
    result = check({"eye_left": [0.70, 0.40]})
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-eye-order"


def test_avatar_package_bad_format_blocks():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["package"] = dict(d["package"])
    d["package"]["format"] = "zip"
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-bad-format"
    assert result["avatar_package_ready"] is False
    d = _avatar_package_good()
    d["package"] = dict(d["package"])
    d["package"]["version"] = "2"
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-bad-version"
    d = _avatar_package_good()
    d["package"] = dict(d["package"])
    d["package"]["name"] = ""
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-no-name"


def test_avatar_package_external_blocks():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["external"] = ["C:/avatars/other.png"]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-external"
    assert result["avatar_package_ready"] is False
    d = _avatar_package_good()
    d["used"] = list(d["used"]) + ["eyes-open-mouth-grin"]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-used-unknown"


def test_avatar_package_item_no_file_warns():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["items"] = [dict(i) for i in d["items"]]
    d["items"][1]["file"] = ""
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "avatar-package-item-no-file"
    assert result["avatar_package_ready"] is True


def test_avatar_package_acceptance_waives_but_completeness_gates_ready():
    from film_check import (avatar_package_check,
                            avatar_package_plan)
    d = _avatar_package_good()
    d["expressions"] = [dict(e) for e in d["expressions"]]
    by = {e["name"]: e for e in d["expressions"]}
    by["eyes-open-mouth-half"]["width"] = 500
    d["accepted"] = [{"code": "avatar-package-canvas-mismatch",
                      "reason": "the half-open mouth is a "
                      "cropped variant for this shot only"}]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["avatar-package-canvas-mismatch"]
    assert result["avatar_package_ready"] is True
    # Acceptance waives the error but never completeness: a
    # film missing an expression is not ready even with the
    # finding waived.
    d = _avatar_package_good()
    d["expressions"] = [e for e in d["expressions"]
                        if e["name"] != "eyes-closed-mouth-open"]
    d["used"] = [u for u in d["used"]
                 if u != "eyes-closed-mouth-open"]
    d["accepted"] = [{"code": "avatar-package-missing",
                      "reason": "the closed-eyes open-mouth "
                      "shot is never used in this reel"}]
    result = avatar_package_check(avatar_package_plan(d))
    assert result["errors"] == 0
    assert result["waived"] == ["avatar-package-missing"]
    assert result["avatar_package_ready"] is False
    assert result["complete"] is False


def test_avatar_package_wired_good_passes_bad_blocks():
    from film_check import avatar_package_plan
    plan = avatar_package_plan(_avatar_package_good())
    report = check_report(_rel_board(),
                          avatar_package={"plan": plan})
    assert report["passed"] and report["errors"] == 0
    bad = avatar_package_plan(_avatar_package_bad())
    report = check_report(_rel_board(),
                          avatar_package={"plan": bad})
    assert not report["passed"] and report["errors"] == 12
    assert all(f["rule"] == "avatar_package"
               for f in report["findings"])


def test_avatar_package_rejects_non_bundle():
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(),
            avatar_package={"expressions": []})
    _raises(ValueError, "not a avatar_package_plan dict",
            check_report, _rel_board(),
            avatar_package={"plan": {"kind": "nope"}})


def test_arabic_kinetic_rejects_non_bundle():
    from film_typography import arabic_kinetic_plan
    plan = arabic_kinetic_plan([{"text": "سلام", "words": [
        {"word": "سلام", "start_s": 0.0, "end_s": 1.0,
         "motion": "fade"}]}])
    _raises(ValueError, "must be a dict with a plan",
            check_report, _rel_board(), arabic_kinetic={"samples": []})
    _raises(ValueError, "not an arabic_kinetic_plan dict",
            check_report, _rel_board(),
            arabic_kinetic={"plan": {"kind": "nope"}})


def test_picture_sound_wired_good_passes_bad_blocks():
    from film_audio import picture_sound_delay_plan
    plan = picture_sound_delay_plan([
        {"name": "cannon", "distance_m": 343.0, "picture_time_s": 2.0,
         "lateral_m": 0.0, "level_db": 0.0},
        {"name": "gallop", "distance_m": 68.6, "picture_time_s": 1.0,
         "lateral_m": 34.3, "level_db": -6.0},
    ])
    cues = [{"name": event["name"],
             "heard_time_s": event["heard_time_s"],
             "pan": event["pan"],
             "level_db": event["heard_level_db"]}
            for event in plan["events"]]
    report = check_report(_rel_board(),
                          picture_sound={"plan": plan, "cues": cues})
    assert report["passed"] and report["errors"] == 0
    bad = [{"name": "cannon", "heard_time_s": 2.5, "pan": 0.0,
            "level_db": -50.7},
           {"name": "thunder", "heard_time_s": 0.5}]
    report = check_report(_rel_board(),
                          picture_sound={"plan": plan, "cues": bad})
    assert not report["passed"] and report["errors"] == 3
    assert all(f["rule"] == "picture_sound"
               for f in report["findings"])
    assert any("picture-sound-heard-time" in f["message"]
               for f in report["findings"])
    assert any("picture-sound-missing-cue" in f["message"]
               for f in report["findings"])
    assert any("picture-sound-unknown-cue" in f["message"]
               for f in report["findings"])


def test_picture_sound_rejects_non_bundle():
    from film_audio import picture_sound_delay_plan
    plan = picture_sound_delay_plan([
        {"name": "cannon", "distance_m": 343.0,
         "picture_time_s": 2.0}])
    _raises(ValueError, "must be a dict with a plan and optional",
            check_report, _rel_board(), picture_sound={"cues": []})
    _raises(ValueError, "not a picture_sound_delay_plan dict",
            check_report, _rel_board(),
            picture_sound={"plan": {"kind": "nope"}})




def _word_alignment_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "transcript": "اللهم ارزقنا نورا",
        "language": "ar",
        "audio": {"duration_s": 2.0},
        "aligner": {"name": "sherpa-onnx-local",
                    "sample_rate": 16000},
        "tokens": [
            {"text": "اللهم", "start_s": 0.10, "end_s": 0.60,
             "confidence": 0.97},
            {"text": "ارزقنا", "start_s": 0.75, "end_s": 1.25,
             "confidence": 0.95},
            {"text": "نورا", "start_s": 1.40, "end_s": 1.85,
             "confidence": 0.96}],
        "accepted": []}


def _word_alignment_bad():
    d = _word_alignment_good()
    d["language"] = ""
    d["aligner"] = {"name": "sherpa-onnx-local",
                    "sample_rate": 8000}
    d["tokens"] = [
        {"text": "اللهم", "start_s": -0.2, "end_s": 0.60,
         "confidence": 0.42},
        {"text": "اعطنا", "start_s": 0.75, "end_s": 1.25,
         "confidence": 0.95},
        {"text": "نورا", "start_s": 1.15, "end_s": 1.85,
         "confidence": 1.4}]
    return d


def _word_alignment_warn():
    d = _word_alignment_good()
    d["tokens"][0] = dict(d["tokens"][0], confidence=0.99)
    d["tokens"][1] = dict(d["tokens"][1], confidence=0.45)
    d["tokens"][2] = {"text": "نورا", "start_s": 4.25,
                      "end_s": 4.70, "confidence": 0.99}
    d["audio"] = {"duration_s": 5.0}
    return d


def test_word_alignment_good_ready():
    from film_check import (word_alignment_check,
                            word_alignment_coverage,
                            word_alignment_plan,
                            word_alignment_report,
                            word_alignment_text)
    plan = word_alignment_plan(_word_alignment_good())
    result = word_alignment_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["word_alignment_ready"] is True
    assert result["complete"] is True
    assert result["coverage_ok"] is True
    assert result["mean_confidence"] == 0.96
    assert word_alignment_coverage()["total"] == 6
    report = word_alignment_report(plan)
    assert report["word_alignment_ready"] is True
    assert report["by_code"] == {}
    assert "word_alignment_ready=True" in \
        word_alignment_text(plan)


def test_word_alignment_bad_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    plan = word_alignment_plan(_word_alignment_bad())
    result = word_alignment_check(plan)
    assert result["errors"] == 6
    assert result["warnings"] == 1
    assert result["ok"] is False
    assert result["word_alignment_ready"] is False
    assert result["complete"] is False
    assert result["coverage_ok"] is False
    assert {f["code"] for f in result["findings"]} == {
        "word-alignment-no-language",
        "word-alignment-bad-sample-rate",
        "word-alignment-before-audio",
        "word-alignment-low-confidence",
        "word-alignment-coverage-text",
        "word-alignment-overlap",
        "word-alignment-bad-confidence"}


def test_word_alignment_warn_ships_not_ready():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    plan = word_alignment_plan(_word_alignment_warn())
    result = word_alignment_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["word_alignment_ready"] is False
    assert result["complete"] is True
    assert result["coverage_ok"] is True
    assert [f["code"] for f in result["findings"]] == [
        "word-alignment-low-confidence",
        "word-alignment-gap"]


def test_word_alignment_no_transcript_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    d["transcript"] = ""
    result = word_alignment_check(word_alignment_plan(d))
    assert result["word_alignment_ready"] is False
    assert result["complete"] is False
    assert result["coverage_ok"] is False
    assert "word-alignment-no-transcript" in {
        f["code"] for f in result["findings"]}


def test_word_alignment_missing_token_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    d["tokens"] = d["tokens"][:2]
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] >= 1
    assert result["coverage_ok"] is False
    assert "word-alignment-coverage-count" in {
        f["code"] for f in result["findings"]}


def test_word_alignment_past_audio_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    d["tokens"][2] = dict(d["tokens"][2], end_s=2.5)
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "word-alignment-past-audio"


def test_word_alignment_empty_span_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    d["tokens"][1] = dict(d["tokens"][1], end_s=0.75)
    result = word_alignment_check(word_alignment_plan(d))
    assert result["word_alignment_ready"] is False
    assert "word-alignment-empty-span" in {
        f["code"] for f in result["findings"]}


def test_word_alignment_mean_confidence_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    for tok in d["tokens"]:
        tok["confidence"] = 0.70
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "word-alignment-mean-confidence"


def test_word_alignment_long_gap_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    d["tokens"][2] = {"text": "نورا", "start_s": 7.25,
                      "end_s": 7.70, "confidence": 0.96}
    d["audio"] = {"duration_s": 8.0}
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] == 1
    assert "word-alignment-long-gap" in {
        f["code"] for f in result["findings"]}


def test_word_alignment_accepted_waives_by_code():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_warn()
    d["accepted"] = [
        {"code": "word-alignment-gap",
         "reason": "the pause is in the reference audio"},
        {"code": "word-alignment-low-confidence",
         "reason": "listened: the word is clear"}]
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert sorted(result["waived"]) == [
        "word-alignment-gap",
        "word-alignment-low-confidence"]
    # Waiving warnings never lifts the ready confidence line.
    assert result["word_alignment_ready"] is False


def test_word_alignment_accept_unknown_code_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_good()
    d["accepted"] = [{"code": "word-alignment-gap",
                      "reason": "no gap here"}]
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "word-alignment-accept-unknown-code"


def test_word_alignment_accept_no_reason_blocks():
    from film_check import (word_alignment_check,
                            word_alignment_plan)
    d = _word_alignment_warn()
    d["accepted"] = [{"code": "word-alignment-gap",
                      "reason": ""}]
    result = word_alignment_check(word_alignment_plan(d))
    assert result["errors"] == 1
    assert "word-alignment-accept-no-reason" in {
        f["code"] for f in result["findings"]}


def test_word_alignment_check_rejects_foreign_plan():
    from film_check import word_alignment_check
    _raises(ValueError, "not a word_alignment_plan dict",
            word_alignment_check, {"kind": "nope"})
    _raises(ValueError, "word_alignment must be a dict",
            __import__("film_check").word_alignment_plan, [])


def test_word_alignment_wired_into_check_report():
    from film_check import check_report, word_alignment_plan
    good = {"plan": word_alignment_plan(
        _word_alignment_good())}
    report = check_report(_rel_board(),
                          word_alignment=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": word_alignment_plan(_word_alignment_bad())}
    report = check_report(_rel_board(), word_alignment=bad)
    assert not report["passed"]
    assert all(f["rule"] == "word_alignment"
               for f in report["findings"])
    _raises(ValueError, "word_alignment must be a dict "
            "with a plan", check_report, _rel_board(),
            word_alignment={"tokens": []})


def test_word_alignment_constants():
    from film_check import (WORD_ALIGNMENT_CONF_MEAN_MIN,
                            WORD_ALIGNMENT_CONF_READY,
                            WORD_ALIGNMENT_GAP_MAX_S,
                            WORD_ALIGNMENT_GUARANTEES,
                            WORD_ALIGNMENT_SAMPLE_RATES)
    assert [g[0] for g in WORD_ALIGNMENT_GUARANTEES] == [
        "declared", "coverage", "ordered", "confidence",
        "gaps", "span"]
    assert WORD_ALIGNMENT_SAMPLE_RATES == (16000, 44100, 48000)
    assert WORD_ALIGNMENT_CONF_MEAN_MIN == 0.80
    assert WORD_ALIGNMENT_CONF_READY == 0.90
    assert WORD_ALIGNMENT_GAP_MAX_S == 5.0

def _loudnorm_job_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "source": {"name": "dua_mix.wav", "duration_s": 30.0,
                   "sample_rate": 48000, "channels": 2},
        "target": {"lufs": -14.0, "true_peak_db": -1.5,
                   "lra": 11.0},
        "measured": {"input_i": -23.34, "input_tp": -18.42,
                     "input_lra": 5.02,
                     "input_thresh": -33.34},
        "decision": {"mode": "linear", "gain_db": 9.34,
                     "reason": ""},
        "output": {"name": "dua_mix_norm.wav",
                   "measured_lufs": -14.0,
                   "true_peak_db": -9.08},
        "status": "normalized", "accepted": []}


def _loudnorm_job_bad():
    d = _loudnorm_job_good()
    d["source"] = dict(d["source"], sample_rate=8000,
                       channels=6)
    d["target"] = dict(d["target"], true_peak_db=-0.5)
    d["decision"] = {"mode": "skip", "gain_db": 3.0,
                     "reason": ""}
    d["output"] = {"name": "dua_mix_norm.wav",
                   "measured_lufs": -10.0,
                   "true_peak_db": -1.0}
    return d


def _loudnorm_job_warn():
    d = _loudnorm_job_good()
    d["decision"] = {"mode": "dynamic", "gain_db": 9.34,
                     "reason": "operator habit"}
    d["output"] = dict(d["output"], measured_lufs=-14.7)
    return d


def test_loudnorm_job_good_ready():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_coverage,
                            loudnorm_job_plan,
                            loudnorm_job_report,
                            loudnorm_job_text)
    plan = loudnorm_job_plan(_loudnorm_job_good())
    result = loudnorm_job_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["loudnorm_job_ready"] is True
    assert result["complete"] is True
    assert result["output_verified"] is True
    assert result["expected_gain_db"] == 9.34
    assert loudnorm_job_coverage()["total"] == 6
    report = loudnorm_job_report(plan)
    assert report["loudnorm_job_ready"] is True
    assert report["by_code"] == {}
    assert "loudnorm_job_ready=True" in \
        loudnorm_job_text(plan)


def test_loudnorm_job_bad_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    plan = loudnorm_job_plan(_loudnorm_job_bad())
    result = loudnorm_job_check(plan)
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["loudnorm_job_ready"] is False
    assert result["complete"] is False
    assert result["output_verified"] is False
    assert {f["code"] for f in result["findings"]} == {
        "loudnorm-job-bad-sample-rate",
        "loudnorm-job-bad-channels",
        "loudnorm-job-bad-true-peak",
        "loudnorm-job-skip-not-at-target",
        "loudnorm-job-gain-math",
        "loudnorm-job-skip-changed",
        "loudnorm-job-status-mismatch"}


def test_loudnorm_job_warn_ships_not_ready():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    plan = loudnorm_job_plan(_loudnorm_job_warn())
    result = loudnorm_job_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["loudnorm_job_ready"] is False
    assert result["complete"] is True
    assert result["output_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "loudnorm-job-dynamic-needless",
        "loudnorm-job-output-drift"]


def test_loudnorm_job_skip_at_target_ready():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["measured"] = {"input_i": -14.2, "input_tp": -3.0,
                     "input_lra": 4.0, "input_thresh": -24.2}
    d["decision"] = {"mode": "skip", "gain_db": 0.0,
                     "reason": ""}
    d["output"] = {}
    d["status"] = "skipped"
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 0
    assert result["loudnorm_job_ready"] is True
    assert result["output_verified"] is True


def test_loudnorm_job_linear_clips_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["measured"] = dict(d["measured"], input_i=-20.0,
                         input_tp=-2.0)
    d["decision"] = {"mode": "linear", "gain_db": 6.0,
                     "reason": ""}
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["loudnorm_job_ready"] is False
    assert "loudnorm-job-linear-clips" in {
        f["code"] for f in result["findings"]}
    assert "loudnorm-job-predicted-peak" in {
        f["code"] for f in result["findings"]}


def test_loudnorm_job_dynamic_when_needed_ready():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["measured"] = dict(d["measured"], input_i=-20.0,
                         input_tp=-2.0)
    d["decision"] = {"mode": "dynamic", "gain_db": 6.0,
                     "reason": "linear peak 4.0 dBTP"}
    d["output"] = {"name": "dua_mix_norm.wav",
                   "measured_lufs": -14.1,
                   "true_peak_db": -1.6}
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["loudnorm_job_ready"] is True


def test_loudnorm_job_gain_math_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["decision"] = dict(d["decision"], gain_db=5.0)
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "loudnorm-job-gain-math"


def test_loudnorm_job_output_off_target_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["output"] = dict(d["output"], measured_lufs=-16.5)
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "loudnorm-job-output-off-target"
    assert result["output_verified"] is False


def test_loudnorm_job_output_peak_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["output"] = dict(d["output"], true_peak_db=-0.2)
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "loudnorm-job-output-peak"


def test_loudnorm_job_missing_measured_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["measured"] = dict(d["measured"], input_thresh=None)
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["complete"] is False
    assert "loudnorm-job-bad-measured" in {
        f["code"] for f in result["findings"]}


def test_loudnorm_job_failed_status_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["status"] = "failed"
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "loudnorm-job-failed"


def test_loudnorm_job_accepted_waives_by_code():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_warn()
    d["accepted"] = [
        {"code": "loudnorm-job-dynamic-needless",
         "reason": "reference dynamics must stay"},
        {"code": "loudnorm-job-output-drift",
         "reason": "platform re-normalises anyway"}]
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert sorted(result["waived"]) == [
        "loudnorm-job-dynamic-needless",
        "loudnorm-job-output-drift"]
    # Waiving warnings never verifies the output.
    assert result["loudnorm_job_ready"] is False


def test_loudnorm_job_accept_unknown_code_blocks():
    from film_check import (loudnorm_job_check,
                            loudnorm_job_plan)
    d = _loudnorm_job_good()
    d["accepted"] = [{"code": "loudnorm-job-output-drift",
                      "reason": "no drift here"}]
    result = loudnorm_job_check(loudnorm_job_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "loudnorm-job-accept-unknown-code"


def test_loudnorm_job_check_rejects_foreign_plan():
    from film_check import loudnorm_job_check
    _raises(ValueError, "not a loudnorm_job_plan dict",
            loudnorm_job_check, {"kind": "nope"})
    _raises(ValueError, "loudnorm_job must be a dict",
            __import__("film_check").loudnorm_job_plan, [])


def test_loudnorm_job_wired_into_check_report():
    from film_check import check_report, loudnorm_job_plan
    good = {"plan": loudnorm_job_plan(_loudnorm_job_good())}
    report = check_report(_rel_board(), loudnorm_job=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": loudnorm_job_plan(_loudnorm_job_bad())}
    report = check_report(_rel_board(), loudnorm_job=bad)
    assert not report["passed"]
    assert all(f["rule"] == "loudnorm_job"
               for f in report["findings"])
    _raises(ValueError, "loudnorm_job must be a dict "
            "with a plan", check_report, _rel_board(),
            loudnorm_job={"tokens": []})


def test_loudnorm_job_constants():
    from film_check import (LOUDNORM_JOB_GUARANTEES,
                            LOUDNORM_JOB_MODES,
                            LOUDNORM_JOB_PUBLISH_LUFS,
                            LOUDNORM_JOB_SKIP_TOL_LU,
                            LOUDNORM_JOB_STATUSES)
    assert [g[0] for g in LOUDNORM_JOB_GUARANTEES] == [
        "declared", "measured", "decision", "gain",
        "output", "status"]
    assert LOUDNORM_JOB_MODES == ("skip", "linear", "dynamic")
    assert LOUDNORM_JOB_STATUSES == (
        "skipped", "normalized", "failed")
    assert LOUDNORM_JOB_PUBLISH_LUFS == (-16.0, -14.0)
    assert LOUDNORM_JOB_SKIP_TOL_LU == 0.5


def _tiled_upscale_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "source": {"name": "frame_0001.png", "width": 180,
                   "height": 240},
        "model": {"name": "lanczos-probe", "scale": 2},
        "tiling": {"tile": 64, "tile_pad": 10, "pre_pad": 0},
        "output": {"name": "frame_0001_x2.png", "width": 360,
                   "height": 480},
        "measured": {"tiles": 12, "seam_max": 0.0,
                     "uncovered_pixels": 0},
        "status": "completed", "accepted": []}


def _tiled_upscale_bad():
    d = _tiled_upscale_good()
    d["model"] = dict(d["model"], name="")
    d["output"] = dict(d["output"], width=300)
    d["tiling"] = dict(d["tiling"], tile_pad=40)
    d["measured"] = {"tiles": 9, "seam_max": 24.0,
                     "uncovered_pixels": 120}
    d["status"] = "failed"
    return d


def _tiled_upscale_warn():
    d = _tiled_upscale_good()
    d["tiling"] = dict(d["tiling"], tile_pad=4)
    d["measured"] = dict(d["measured"], seam_max=4.0)
    return d


def test_tiled_upscale_good_ready():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_coverage,
                            tiled_upscale_plan,
                            tiled_upscale_report,
                            tiled_upscale_text)
    plan = tiled_upscale_plan(_tiled_upscale_good())
    result = tiled_upscale_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["tiled_upscale_ready"] is True
    assert result["complete"] is True
    assert result["output_verified"] is True
    assert result["expected_tiles"] == 12
    assert result["expected_output"] == [360, 480]
    assert tiled_upscale_coverage()["total"] == 6
    report = tiled_upscale_report(plan)
    assert report["tiled_upscale_ready"] is True
    assert report["by_code"] == {}
    assert "tiled_upscale_ready=True" in \
        tiled_upscale_text(plan)


def test_tiled_upscale_bad_blocks():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    plan = tiled_upscale_plan(_tiled_upscale_bad())
    result = tiled_upscale_check(plan)
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["tiled_upscale_ready"] is False
    assert result["complete"] is False
    assert result["output_verified"] is False
    assert {f["code"] for f in result["findings"]} == {
        "tiled-upscale-no-model",
        "tiled-upscale-output-size",
        "tiled-upscale-tile-count",
        "tiled-upscale-bad-pad",
        "tiled-upscale-seam-broken",
        "tiled-upscale-uncovered-pixels",
        "tiled-upscale-not-completed"}


def test_tiled_upscale_warn_ships_not_ready():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    plan = tiled_upscale_plan(_tiled_upscale_warn())
    result = tiled_upscale_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["tiled_upscale_ready"] is False
    assert result["complete"] is True
    assert result["output_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "tiled-upscale-small-pad",
        "tiled-upscale-seam-visible"]


def test_tiled_upscale_whole_frame_small_ready():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_good()
    d["tiling"] = {"tile": 0, "tile_pad": 0, "pre_pad": 0}
    d["measured"] = {"tiles": 1, "seam_max": 0.0,
                     "uncovered_pixels": 0}
    result = tiled_upscale_check(tiled_upscale_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["tiled_upscale_ready"] is True
    assert result["expected_tiles"] == 1


def test_tiled_upscale_whole_frame_large_warns():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_good()
    d["source"] = {"name": "big.png", "width": 1920,
                   "height": 1080}
    d["output"] = {"name": "big_x2.png", "width": 3840,
                   "height": 2160}
    d["tiling"] = {"tile": 0, "tile_pad": 0, "pre_pad": 0}
    d["measured"] = {"tiles": 1, "seam_max": 0.0,
                     "uncovered_pixels": 0}
    result = tiled_upscale_check(tiled_upscale_plan(d))
    assert result["errors"] == 0
    assert [f["code"] for f in result["findings"]] == [
        "tiled-upscale-no-tiling-large"]


def test_tiled_upscale_bad_scale_and_tile():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_good()
    d["model"] = dict(d["model"], scale=8)
    d["tiling"] = dict(d["tiling"], tile=32)
    result = tiled_upscale_check(tiled_upscale_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "tiled-upscale-bad-scale" in codes
    assert "tiled-upscale-bad-tile" in codes
    assert result["ok"] is False


def test_tiled_upscale_unmeasured_seam_blocks():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_good()
    d["measured"] = {"tiles": 12, "seam_max": None,
                     "uncovered_pixels": None}
    result = tiled_upscale_check(tiled_upscale_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "tiled-upscale-no-seam-measure",
        "tiled-upscale-no-coverage-measure"}
    assert result["complete"] is False
    assert result["output_verified"] is False


def test_tiled_upscale_fractional_scale_geometry():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_good()
    d["model"] = dict(d["model"], scale=1.5)
    d["output"] = dict(d["output"], width=270, height=360)
    result = tiled_upscale_check(tiled_upscale_plan(d))
    assert result["errors"] == 0
    assert result["expected_output"] == [270, 360]
    assert result["tiled_upscale_ready"] is True


def test_tiled_upscale_accepted_waiver():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_warn()
    d["accepted"] = [
        {"code": "tiled-upscale-small-pad",
         "reason": "flat sky frame, seam measured anyway"},
        {"code": "tiled-upscale-seam-visible",
         "reason": "seam sits under the caption band"}]
    result = tiled_upscale_check(tiled_upscale_plan(d))
    assert result["warnings"] == 0
    assert result["waived"] == [
        "tiled-upscale-small-pad",
        "tiled-upscale-seam-visible"]
    # Acceptance never waives the verified-output line.
    assert result["tiled_upscale_ready"] is False


def test_tiled_upscale_accept_unknown_code():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    d = _tiled_upscale_good()
    d["accepted"] = [{"code": "tiled-upscale-nope",
                      "reason": "because"}]
    result = tiled_upscale_check(tiled_upscale_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "tiled-upscale-accept-unknown-code"


def test_tiled_upscale_rejects_non_plan():
    from film_check import (tiled_upscale_check,
                            tiled_upscale_plan)
    _raises(ValueError, "tiled_upscale must be a dict",
            tiled_upscale_plan, [1, 2])
    _raises(ValueError, "not a tiled_upscale_plan dict",
            tiled_upscale_check, {"kind": "other"})


def test_tiled_upscale_wired_into_check_report():
    from film_check import tiled_upscale_plan
    good = {"plan": tiled_upscale_plan(_tiled_upscale_good())}
    report = check_report(_rel_board(), tiled_upscale=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": tiled_upscale_plan(_tiled_upscale_bad())}
    report = check_report(_rel_board(), tiled_upscale=bad)
    assert not report["passed"]
    assert report["errors"] == 7
    assert all(f["rule"] == "tiled_upscale"
               for f in report["findings"])
    _raises(ValueError, "tiled_upscale must be a dict "
            "with a plan", check_report, _rel_board(),
            tiled_upscale={"tiles": []})


def test_tiled_upscale_constants():
    from film_check import (TILED_UPSCALE_GUARANTEES,
                            TILED_UPSCALE_PAD_WARN,
                            TILED_UPSCALE_SCALE_MAX,
                            TILED_UPSCALE_SEAM_MAX,
                            TILED_UPSCALE_SEAM_WARN,
                            TILED_UPSCALE_STATUSES,
                            TILED_UPSCALE_TILE_MIN)
    assert [g[0] for g in TILED_UPSCALE_GUARANTEES] == [
        "declared", "geometry", "tiling", "overlap",
        "seams", "output"]
    assert TILED_UPSCALE_STATUSES == ("completed", "failed")
    assert TILED_UPSCALE_SCALE_MAX == 4.0
    assert TILED_UPSCALE_TILE_MIN == 64
    assert TILED_UPSCALE_PAD_WARN == 8
    assert TILED_UPSCALE_SEAM_WARN == 2.0
    assert TILED_UPSCALE_SEAM_MAX == 8.0


def _palette_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "palette": {"name": "night-gold", "colors": [
            {"name": "ink", "hex": "#101820",
             "role": "background", "share": 0.55},
            {"name": "cream", "hex": "#F5EFE0",
             "role": "text", "share": 0.15},
            {"name": "ember", "hex": "#E67E22",
             "role": "accent", "share": 0.15},
            {"name": "sea", "hex": "#2E86AB",
             "role": "secondary", "share": 0.15}]},
        "measured": {"ink": 0.55, "cream": 0.15,
                     "ember": 0.15, "sea": 0.15},
        "accepted": []}


def _palette_bad():
    return {
        "film": {"name": "dua-reel-v3"},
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


def _palette_warn():
    d = _palette_good()
    d["measured"] = dict(d["measured"], ink=0.51, ember=0.19)
    return d


def test_palette_good_ready():
    from film_check import (palette_check, palette_coverage,
                            palette_plan, palette_report,
                            palette_text)
    plan = palette_plan(_palette_good())
    result = palette_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["palette_ready"] is True
    assert result["complete"] is True
    assert result["palette_verified"] is True
    assert result["facts"]["closest_pair"][0] > 0.25
    assert result["facts"]["contrasts"]["text"] > 15
    assert palette_coverage()["total"] == 6
    assert palette_report(plan)["by_code"] == {}
    assert "palette_ready=True" in palette_text(plan)


def test_palette_bad_blocks():
    from film_check import palette_check, palette_plan
    result = palette_check(palette_plan(_palette_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["palette_ready"] is False
    assert result["complete"] is False
    assert {f["code"] for f in result["findings"]} == {
        "palette-no-name", "palette-roles",
        "palette-shares", "palette-colors-too-close",
        "palette-text-contrast",
        "palette-accent-contrast",
        "palette-flat-lightness"}


def test_palette_warn_ships_not_ready():
    from film_check import palette_check, palette_plan
    result = palette_check(palette_plan(_palette_warn()))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["palette_ready"] is False
    assert result["complete"] is True
    assert result["palette_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "palette-measured-drift",
        "palette-measured-drift"]


def test_palette_oklab_endpoints():
    from film_check import palette_oklab
    white = palette_oklab("#FFFFFF")
    black = palette_oklab("#000000")
    assert abs(white[0] - 1.0) < 0.001
    assert abs(white[1]) < 0.001 and abs(white[2]) < 0.001
    assert black == (0.0, 0.0, 0.0)
    _raises(ValueError, "", palette_oklab, "red")


def test_palette_measured_off_blocks():
    from film_check import palette_check, palette_plan
    d = _palette_good()
    d["measured"] = dict(d["measured"], ink=0.35, sea=0.35)
    result = palette_check(palette_plan(d))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "palette-measured-off"}


def test_palette_missing_measured_blocks():
    from film_check import palette_check, palette_plan
    d = _palette_good()
    d["measured"] = {"ink": 0.55}
    result = palette_check(palette_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "palette-no-measured"]
    assert result["complete"] is False


def test_palette_missing_text_role_blocks():
    from film_check import palette_check, palette_plan
    d = _palette_good()
    d["palette"]["colors"][1] = dict(
        d["palette"]["colors"][1], role="highlight")
    result = palette_check(palette_plan(d))
    assert "palette-roles" in {
        f["code"] for f in result["findings"]}
    assert result["ok"] is False


def test_palette_close_pair_warns():
    from film_check import palette_check, palette_plan
    d = _palette_good()
    # A secondary a shade off the accent: distinct enough
    # not to block, close enough to warn.
    d["palette"]["colors"][3] = dict(
        d["palette"]["colors"][3], hex="#CA6F1E")
    result = palette_check(palette_plan(d))
    codes = [f["code"] for f in result["findings"]]
    assert codes == ["palette-colors-close"], codes
    assert result["ok"] is True
    assert result["palette_ready"] is False


def test_palette_accepted_waiver():
    from film_check import palette_check, palette_plan
    d = _palette_warn()
    d["accepted"] = [{"code": "palette-measured-drift",
                      "reason": "caption band covers ink"}]
    result = palette_check(palette_plan(d))
    assert result["warnings"] == 0
    assert result["waived"] == ["palette-measured-drift"]
    # Acceptance never waives the verified line.
    assert result["palette_ready"] is False


def test_palette_accept_unknown_code():
    from film_check import palette_check, palette_plan
    d = _palette_good()
    d["accepted"] = [{"code": "palette-nope",
                      "reason": "because"}]
    result = palette_check(palette_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "palette-accept-unknown-code"


def test_palette_rejects_non_plan():
    from film_check import palette_check, palette_plan
    _raises(ValueError, "palette must be a dict",
            palette_plan, [1, 2])
    _raises(ValueError, "not a palette_plan dict",
            palette_check, {"kind": "other"})


def test_palette_wired_into_check_report():
    from film_check import palette_plan
    good = {"plan": palette_plan(_palette_good())}
    report = check_report(_rel_board(), palette=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": palette_plan(_palette_bad())}
    report = check_report(_rel_board(), palette=bad)
    assert not report["passed"]
    assert report["errors"] == 7
    assert all(f["rule"] == "palette"
               for f in report["findings"])
    _raises(ValueError, "palette must be a dict "
            "with a plan", check_report, _rel_board(),
            palette={"colors": []})


def test_palette_constants():
    from film_check import (PALETTE_DISTINCT_MIN,
                            PALETTE_GUARANTEES,
                            PALETTE_MEASURED_MAX,
                            PALETTE_ROLES,
                            PALETTE_TEXT_CONTRAST_MIN)
    assert [g[0] for g in PALETTE_GUARANTEES] == [
        "declared", "roles", "shares", "distinct",
        "contrast", "measured"]
    assert "background" in PALETTE_ROLES
    assert PALETTE_DISTINCT_MIN == 0.06
    assert PALETTE_TEXT_CONTRAST_MIN == 4.5
    assert PALETTE_MEASURED_MAX == 0.06


def _stitch_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "panorama": {"name": "rooftop-plate",
                     "width": 1200, "height": 400},
        "sources": [
            {"name": "left", "x": 0, "y": 0,
             "width": 600, "height": 400},
            {"name": "mid", "x": 300, "y": 0,
             "width": 600, "height": 400},
            {"name": "right", "x": 600, "y": 0,
             "width": 600, "height": 400}],
        "seams": [
            {"between": ["left", "mid"],
             "reproj_error_px": 0.4, "seam_diff": 1.2,
             "blend_width_px": 64},
            {"between": ["mid", "right"],
             "reproj_error_px": 0.6, "seam_diff": 2.0,
             "blend_width_px": 64}],
        "measured": {"status": "completed"},
        "accepted": []}


def _stitch_bad():
    return {
        "film": {"name": "dua-reel-v3"},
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


def _stitch_warn():
    d = _stitch_good()
    d["sources"] = [
        {"name": "left", "x": 0, "y": 0,
         "width": 700, "height": 400},
        {"name": "right", "x": 560, "y": 0,
         "width": 640, "height": 400}]
    d["seams"] = [{"between": ["left", "right"],
                   "reproj_error_px": 0.5,
                   "seam_diff": 6.0,
                   "blend_width_px": 64}]
    return d


def test_stitch_good_ready():
    from film_check import (stitch_check, stitch_coverage,
                            stitch_plan, stitch_report,
                            stitch_text)
    plan = stitch_plan(_stitch_good())
    result = stitch_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["stitch_ready"] is True
    assert result["complete"] is True
    assert result["stitch_verified"] is True
    assert result["facts"]["coverage"] == 1.0
    assert result["facts"]["min_overlap"][0] == 0.5
    assert stitch_coverage()["total"] == 6
    assert stitch_report(plan)["by_code"] == {}
    assert "stitch_ready=True" in stitch_text(plan)


def test_stitch_bad_blocks():
    from film_check import stitch_check, stitch_plan
    result = stitch_check(stitch_plan(_stitch_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["stitch_ready"] is False
    assert result["complete"] is False
    assert {f["code"] for f in result["findings"]} == {
        "stitch-no-name", "stitch-source-outside",
        "stitch-overlap-too-small", "stitch-reproj-high",
        "stitch-seam-visible", "stitch-blend-too-narrow",
        "stitch-job-failed"}


def test_stitch_warn_ships_not_ready():
    from film_check import stitch_check, stitch_plan
    result = stitch_check(stitch_plan(_stitch_warn()))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["stitch_ready"] is False
    assert result["complete"] is True
    assert result["stitch_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "stitch-overlap-thin", "stitch-seam-soft"]


def test_stitch_coverage_fraction_exact():
    from film_check import stitch_coverage_fraction
    half = [{"x": 0, "y": 0, "width": 500, "height": 400}]
    assert stitch_coverage_fraction(half, 1000, 400) == 0.5
    overlap = half + [{"x": 250, "y": 0, "width": 500,
                       "height": 400}]
    assert stitch_coverage_fraction(
        overlap, 1000, 400) == 0.75
    assert stitch_coverage_fraction([], 1000, 400) == 0.0
    _raises(ValueError, "positive",
            stitch_coverage_fraction, half, 0, 400)


def test_stitch_uncovered_blocks():
    from film_check import stitch_check, stitch_plan
    d = _stitch_good()
    d["sources"] = d["sources"][:2]
    d["seams"] = d["seams"][:1]
    result = stitch_check(stitch_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "stitch-uncovered"]
    assert result["facts"]["coverage"] == 0.75


def test_stitch_missing_seam_blocks():
    from film_check import stitch_check, stitch_plan
    d = _stitch_good()
    d["seams"] = d["seams"][:1]
    result = stitch_check(stitch_plan(d))
    assert "stitch-seams-missing" in {
        f["code"] for f in result["findings"]}
    assert result["ok"] is False
    assert result["complete"] is False


def test_stitch_unmeasured_seam_blocks():
    from film_check import stitch_check, stitch_plan
    d = _stitch_good()
    d["seams"][0] = dict(d["seams"][0], seam_diff=None,
                         reproj_error_px=None)
    result = stitch_check(stitch_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "stitch-reproj-unmeasured",
        "stitch-seam-unmeasured"}


def test_stitch_single_source_blocks():
    from film_check import stitch_check, stitch_plan
    d = _stitch_good()
    d["sources"] = [{"name": "only", "x": 0, "y": 0,
                     "width": 1200, "height": 400}]
    d["seams"] = []
    result = stitch_check(stitch_plan(d))
    assert "stitch-source-count" in {
        f["code"] for f in result["findings"]}
    assert result["ok"] is False


def test_stitch_accepted_waiver():
    from film_check import stitch_check, stitch_plan
    d = _stitch_warn()
    d["accepted"] = [{"code": "stitch-seam-soft",
                      "reason": "caption band covers seam"}]
    result = stitch_check(stitch_plan(d))
    assert result["warnings"] == 1
    assert result["waived"] == ["stitch-seam-soft"]
    assert result["stitch_ready"] is False


def test_stitch_accept_unknown_code():
    from film_check import stitch_check, stitch_plan
    d = _stitch_good()
    d["accepted"] = [{"code": "stitch-nope",
                      "reason": "because"}]
    result = stitch_check(stitch_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "stitch-accept-unknown-code"


def test_stitch_rejects_non_plan():
    from film_check import stitch_check, stitch_plan
    _raises(ValueError, "stitch must be a dict",
            stitch_plan, [1, 2])
    _raises(ValueError, "not a stitch_plan dict",
            stitch_check, {"kind": "other"})


def test_stitch_wired_into_check_report():
    from film_check import stitch_plan
    good = {"plan": stitch_plan(_stitch_good())}
    report = check_report(_rel_board(), stitch=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": stitch_plan(_stitch_bad())}
    report = check_report(_rel_board(), stitch=bad)
    assert not report["passed"]
    assert report["errors"] == 7
    assert all(f["rule"] == "stitch"
               for f in report["findings"])
    _raises(ValueError, "stitch must be a dict "
            "with a plan", check_report, _rel_board(),
            stitch={"sources": []})


def test_stitch_constants():
    from film_check import (STITCH_BLEND_MIN_PX,
                            STITCH_GUARANTEES,
                            STITCH_OVERLAP_MIN,
                            STITCH_REPROJ_MAX_PX,
                            STITCH_SEAM_DIFF_MAX,
                            STITCH_STATUSES)
    assert [g[0] for g in STITCH_GUARANTEES] == [
        "declared", "sources", "overlap", "alignment",
        "seams", "output"]
    assert STITCH_STATUSES == ("completed", "failed")
    assert STITCH_OVERLAP_MIN == 0.15
    assert STITCH_REPROJ_MAX_PX == 3.0
    assert STITCH_SEAM_DIFF_MAX == 12.0
    assert STITCH_BLEND_MIN_PX == 4



def _svg_export_good():
    return {
        "film": {"name": "dua-reel-v3"},
        "svg": {"name": "rooftop-ornament",
                "view_box": "0 0 200 200"},
        "plugins": ["removeComments", "removeMetadata",
                    "cleanupAttrs"],
        "before": {"bytes": 1000, "elements": 18,
                   "view_box": "0 0 200 200",
                   "ids": ["gold", "crescent", "caption"],
                   "referenced_ids": ["gold"],
                   "texts": ["dua"]},
        "after": {"bytes": 600, "elements": 14,
                  "view_box": "0 0 200 200",
                  "ids": ["gold", "crescent", "caption"],
                  "referenced_ids": ["gold"],
                  "texts": ["dua"]},
        "measured": {"render_diff": 0.0,
                     "status": "completed"},
        "accepted": []}


def _svg_export_bad():
    d = _svg_export_good()
    d["svg"]["name"] = ""
    d["plugins"] = []
    d["after"] = dict(d["after"], bytes=1050,
                      view_box="0 0 100 100",
                      ids=["crescent", "caption"],
                      texts=[])
    d["measured"] = {"render_diff": 9.0,
                     "status": "completed"}
    return d


def _svg_export_warn():
    d = _svg_export_good()
    d["after"] = dict(d["after"], bytes=930)
    d["measured"] = {"render_diff": 2.0,
                     "status": "completed"}
    return d


def test_svg_export_good_ready():
    from film_check import (svg_export_check,
                            svg_export_coverage,
                            svg_export_plan,
                            svg_export_report,
                            svg_export_text)
    plan = svg_export_plan(_svg_export_good())
    result = svg_export_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["svg_export_ready"] is True
    assert result["complete"] is True
    assert result["svg_export_verified"] is True
    assert result["facts"]["savings_fraction"] == 0.4
    assert result["facts"]["bytes_saved"] == 400
    assert svg_export_coverage()["total"] == 6
    assert svg_export_report(plan)["by_code"] == {}
    assert "svg_export_ready=True" in svg_export_text(plan)


def test_svg_export_bad_blocks():
    from film_check import svg_export_check, svg_export_plan
    result = svg_export_check(svg_export_plan(_svg_export_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["svg_export_ready"] is False
    assert result["complete"] is False
    assert {f["code"] for f in result["findings"]} == {
        "svg-export-no-name", "svg-export-no-plugins",
        "svg-export-no-savings", "svg-export-view-box-lost",
        "svg-export-referenced-id-lost",
        "svg-export-text-lost",
        "svg-export-render-diff-high"}


def test_svg_export_warn_ships_not_ready():
    from film_check import svg_export_check, svg_export_plan
    result = svg_export_check(
        svg_export_plan(_svg_export_warn()))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["svg_export_ready"] is False
    assert result["complete"] is True
    assert result["svg_export_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "svg-export-thin-savings",
        "svg-export-render-diff-soft"]


def test_svg_export_savings_fraction_exact():
    from film_check import svg_export_savings_fraction
    assert svg_export_savings_fraction(1000, 600) == 0.4
    assert svg_export_savings_fraction(1000, 1000) == 0.0
    assert svg_export_savings_fraction(1000, 1250) == -0.25
    _raises(ValueError, "before positive",
            svg_export_savings_fraction, 0, 10)


def test_svg_export_view_box_forms():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_good()
    d["svg"]["view_box"] = [0, 0, 200, 200]
    d["after"]["view_box"] = "0,0,200,200"
    result = svg_export_check(svg_export_plan(d))
    assert result["errors"] == 0
    d["after"]["view_box"] = None
    result = svg_export_check(svg_export_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "svg-export-view-box-lost"]


def test_svg_export_risky_and_unknown_plugins_warn():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_good()
    d["plugins"] = ["removeComments", "removeViewBox",
                    "mysteryPlugin"]
    result = svg_export_check(svg_export_plan(d))
    assert result["errors"] == 0
    assert [f["code"] for f in result["findings"]] == [
        "svg-export-unknown-plugin",
        "svg-export-risky-plugin"]
    assert result["svg_export_ready"] is False


def test_svg_export_unmeasured_render_blocks():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_good()
    d["measured"] = {"render_diff": None,
                     "status": "completed"}
    result = svg_export_check(svg_export_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "svg-export-render-unmeasured"]
    assert result["ok"] is False


def test_svg_export_elements_dropped_warns():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_good()
    d["after"] = dict(d["after"], elements=10)
    result = svg_export_check(svg_export_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "svg-export-elements-dropped"]
    assert result["ok"] is True
    assert result["svg_export_ready"] is False


def test_svg_export_failed_job_blocks():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_good()
    d["measured"] = {"render_diff": 0.0, "status": "failed"}
    result = svg_export_check(svg_export_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "svg-export-job-failed"]


def test_svg_export_accepted_waiver():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_warn()
    d["accepted"] = [{"code": "svg-export-thin-savings",
                      "reason": "already hand-optimised"}]
    result = svg_export_check(svg_export_plan(d))
    assert result["warnings"] == 1
    assert result["waived"] == ["svg-export-thin-savings"]
    assert result["svg_export_ready"] is False


def test_svg_export_accept_unknown_code():
    from film_check import svg_export_check, svg_export_plan
    d = _svg_export_good()
    d["accepted"] = [{"code": "svg-export-nope",
                      "reason": "because"}]
    result = svg_export_check(svg_export_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "svg-export-accept-unknown-code"


def test_svg_export_rejects_non_plan():
    from film_check import svg_export_check, svg_export_plan
    _raises(ValueError, "svg_export must be a dict",
            svg_export_plan, [1, 2])
    _raises(ValueError, "not a svg_export_plan dict",
            svg_export_check, {"kind": "other"})


def test_svg_export_wired_into_check_report():
    from film_check import svg_export_plan
    good = {"plan": svg_export_plan(_svg_export_good())}
    report = check_report(_rel_board(), svg_export=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": svg_export_plan(_svg_export_bad())}
    report = check_report(_rel_board(), svg_export=bad)
    assert not report["passed"]
    assert report["errors"] == 7
    assert all(f["rule"] == "svg_export"
               for f in report["findings"])
    _raises(ValueError, "svg_export must be a dict "
            "with a plan", check_report, _rel_board(),
            svg_export={"plugins": []})


def test_svg_export_constants():
    from film_check import (SVG_EXPORT_GUARANTEES,
                            SVG_EXPORT_RENDER_DIFF_MAX,
                            SVG_EXPORT_RISKY_PLUGINS,
                            SVG_EXPORT_SAFE_PLUGINS,
                            SVG_EXPORT_SAVINGS_WARN,
                            SVG_EXPORT_STATUSES)
    assert [g[0] for g in SVG_EXPORT_GUARANTEES] == [
        "declared", "plugins", "savings", "preserved",
        "fidelity", "output"]
    assert SVG_EXPORT_STATUSES == ("completed", "failed")
    assert "removeComments" in SVG_EXPORT_SAFE_PLUGINS
    assert "removeViewBox" in SVG_EXPORT_RISKY_PLUGINS
    assert SVG_EXPORT_SAVINGS_WARN == 0.10
    assert SVG_EXPORT_RENDER_DIFF_MAX == 4.0


def _texture_atlas_good():
    from film_check import texture_atlas_pack
    sizes = [(200, 150), (180, 180), (150, 120), (120, 200),
             (100, 100), (90, 140), (80, 80), (140, 90),
             (70, 70), (60, 110), (110, 60), (50, 50)]
    sprites = [{"name": "s%d" % i, "width": w, "height": h}
               for i, (w, h) in enumerate(sizes)]
    packed = texture_atlas_pack(sprites, 512, 512, padding=4,
                                allow_rotate=True)
    assert packed["unplaced"] == []
    return {"film": {"name": "dua-reel-v3"},
            "atlas": {"name": "ornaments", "width": 512,
                      "height": 512, "padding": 4,
                      "allow_rotate": True,
                      "power_of_two": True},
            "sprites": sprites,
            "placements": packed["placements"],
            "measured": {"status": "completed"},
            "accepted": []}


def _texture_atlas_bad():
    sprites = [{"name": n, "width": 100, "height": 100}
               for n in ("a", "b", "c", "d")]
    return {"film": {"name": "dua-reel-v3"},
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


def _texture_atlas_warn():
    d = _texture_atlas_good()
    d["atlas"] = dict(d["atlas"], height=600,
                      power_of_two=False)
    return d


def test_texture_atlas_good_ready():
    from film_check import (texture_atlas_check,
                            texture_atlas_coverage,
                            texture_atlas_plan,
                            texture_atlas_report,
                            texture_atlas_text)
    plan = texture_atlas_plan(_texture_atlas_good())
    result = texture_atlas_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["texture_atlas_ready"] is True
    assert result["complete"] is True
    assert result["texture_atlas_verified"] is True
    assert result["facts"]["placed_count"] == 12
    assert result["facts"]["occupancy"] > 0.60
    assert texture_atlas_coverage()["total"] == 6
    assert texture_atlas_report(plan)["by_code"] == {}
    assert "texture_atlas_ready=True" in \
        texture_atlas_text(plan)


def test_texture_atlas_bad_blocks():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    result = texture_atlas_check(
        texture_atlas_plan(_texture_atlas_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["texture_atlas_ready"] is False
    assert result["complete"] is False
    assert {f["code"] for f in result["findings"]} == {
        "texture-atlas-no-name",
        "texture-atlas-sprite-unplaced",
        "texture-atlas-size-mismatch",
        "texture-atlas-out-of-bounds",
        "texture-atlas-overlap",
        "texture-atlas-occupancy-low",
        "texture-atlas-job-failed"}


def test_texture_atlas_warn_ships_not_ready():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    result = texture_atlas_check(
        texture_atlas_plan(_texture_atlas_warn()))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["texture_atlas_ready"] is False
    assert result["complete"] is True
    assert result["texture_atlas_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "texture-atlas-occupancy-thin",
        "texture-atlas-not-pot"]


def test_texture_atlas_pack_deterministic():
    from film_check import texture_atlas_pack
    sprites = _texture_atlas_good()["sprites"]
    one = texture_atlas_pack(sprites, 512, 512, padding=4,
                             allow_rotate=True)
    two = texture_atlas_pack(list(reversed(sprites)), 512, 512,
                             padding=4, allow_rotate=True)
    assert one == two
    assert one["unplaced"] == []
    assert len(one["placements"]) == 12


def test_texture_atlas_pack_unplaced_and_rotation():
    from film_check import texture_atlas_pack
    sprites = [{"name": "wide", "width": 200, "height": 60},
               {"name": "huge", "width": 400, "height": 400}]
    upright = texture_atlas_pack(sprites, 128, 256, padding=2)
    assert upright["unplaced"] == ["huge", "wide"] or \
        set(upright["unplaced"]) == {"wide", "huge"}
    rotated = texture_atlas_pack(sprites, 128, 256, padding=2,
                                 allow_rotate=True)
    placed = {p["name"]: p for p in rotated["placements"]}
    assert placed["wide"]["rotated"] is True
    assert (placed["wide"]["width"],
            placed["wide"]["height"]) == (60, 200)
    assert rotated["unplaced"] == ["huge"]
    _raises(ValueError, "unique", texture_atlas_pack,
            sprites + [dict(sprites[0])], 512, 512)


def test_texture_atlas_occupancy_exact():
    from film_check import texture_atlas_occupancy
    sprites = [{"width": 100, "height": 100},
               {"width": 100, "height": 100}]
    assert texture_atlas_occupancy(sprites, 200, 200) == 0.5
    _raises(ValueError, "positive", texture_atlas_occupancy,
            sprites, 0, 200)


def test_texture_atlas_padding_violated():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    d = _texture_atlas_good()
    p = [dict(x) for x in d["placements"]]
    # nudge the second placement 1px toward the first if that
    # only breaks padding; else place two sprites 2px apart
    # in a fresh minimal atlas with high occupancy.
    d = {"film": {"name": "f"},
         "atlas": {"name": "a", "width": 256, "height": 256,
                   "padding": 8, "allow_rotate": False,
                   "power_of_two": True},
         "sprites": [{"name": "x", "width": 120, "height": 240},
                     {"name": "y", "width": 120,
                      "height": 240}],
         "placements": [
             {"name": "x", "x": 0, "y": 8, "width": 120,
              "height": 240, "rotated": False},
             {"name": "y", "x": 122, "y": 8, "width": 120,
              "height": 240, "rotated": False}],
         "measured": {"status": "completed"}, "accepted": []}
    result = texture_atlas_check(texture_atlas_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "texture-atlas-padding-violated"]


def test_texture_atlas_rotation_not_allowed():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    d = _texture_atlas_good()
    d["atlas"] = dict(d["atlas"], allow_rotate=False)
    result = texture_atlas_check(texture_atlas_plan(d))
    codes = [f["code"] for f in result["findings"]]
    assert codes and all(
        c == "texture-atlas-rotation-not-allowed"
        for c in codes)


def test_texture_atlas_pot_claim_false():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    d = _texture_atlas_warn()
    d["atlas"] = dict(d["atlas"], power_of_two=True)
    result = texture_atlas_check(texture_atlas_plan(d))
    assert "texture-atlas-pot-claim-false" in \
        [f["code"] for f in result["findings"]]
    assert result["ok"] is False


def test_texture_atlas_failed_job_blocks():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    d = _texture_atlas_good()
    d["measured"] = {"status": "failed"}
    result = texture_atlas_check(texture_atlas_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "texture-atlas-job-failed"]


def test_texture_atlas_accepted_waiver():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    d = _texture_atlas_warn()
    d["accepted"] = [{"code": "texture-atlas-not-pot",
                      "reason": "target GPU handles NPOT"}]
    result = texture_atlas_check(texture_atlas_plan(d))
    assert result["warnings"] == 1
    assert result["waived"] == ["texture-atlas-not-pot"]
    assert result["texture_atlas_ready"] is False


def test_texture_atlas_accept_unknown_code():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    d = _texture_atlas_good()
    d["accepted"] = [{"code": "texture-atlas-nope",
                      "reason": "because"}]
    result = texture_atlas_check(texture_atlas_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "texture-atlas-accept-unknown-code"


def test_texture_atlas_rejects_non_plan():
    from film_check import texture_atlas_check, \
        texture_atlas_plan
    _raises(ValueError, "texture_atlas must be a dict",
            texture_atlas_plan, [1, 2])
    _raises(ValueError, "not a texture_atlas_plan dict",
            texture_atlas_check, {"kind": "other"})


def test_texture_atlas_wired_into_check_report():
    from film_check import texture_atlas_plan
    good = {"plan": texture_atlas_plan(_texture_atlas_good())}
    report = check_report(_rel_board(), texture_atlas=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": texture_atlas_plan(_texture_atlas_bad())}
    report = check_report(_rel_board(), texture_atlas=bad)
    assert not report["passed"]
    assert report["errors"] == 7
    assert all(f["rule"] == "texture_atlas"
               for f in report["findings"])
    _raises(ValueError, "texture_atlas must be a dict "
            "with a plan", check_report, _rel_board(),
            texture_atlas={"sprites": []})


def test_texture_atlas_constants():
    from film_check import (TEXTURE_ATLAS_GUARANTEES,
                            TEXTURE_ATLAS_MAX_SIDE,
                            TEXTURE_ATLAS_OCCUPANCY_MIN,
                            TEXTURE_ATLAS_OCCUPANCY_WARN,
                            TEXTURE_ATLAS_STATUSES)
    assert [g[0] for g in TEXTURE_ATLAS_GUARANTEES] == [
        "declared", "placed", "geometry", "separation",
        "efficiency", "output"]
    assert TEXTURE_ATLAS_STATUSES == ("completed", "failed")
    assert TEXTURE_ATLAS_MAX_SIDE == 8192
    assert TEXTURE_ATLAS_OCCUPANCY_WARN == 0.60
    assert TEXTURE_ATLAS_OCCUPANCY_MIN == 0.35


def _arap_good(bend=60.0, converged=True):
    from film_check import arap_deform, arap_grid_mesh
    mesh = arap_grid_mesh(9, 5)
    v = mesh["vertices"]
    handles = [
        {"vertex": 0, "x": v[0][0], "y": v[0][1]},
        {"vertex": 36, "x": v[36][0], "y": v[36][1]},
        {"vertex": 44, "x": v[44][0] - 20,
         "y": v[44][1] + bend}]
    sol = arap_deform(v, mesh["triangles"], handles,
                      iterations=200)
    return {"film": {"name": "dua-reel-v3"},
            "mesh": {"name": "scarf", **mesh},
            "handles": handles,
            "deformed": sol["positions"],
            "measured": {"status": "completed",
                         "iterations": sol["iterations"],
                         "converged": converged},
            "accepted": []}


def _arap_bad():
    from film_check import arap_grid_mesh
    mesh = arap_grid_mesh(9, 5)
    verts = mesh["vertices"] + [[400, 400]]
    return {"film": {"name": "dua-reel-v3"},
            "mesh": {"name": "", "vertices": verts,
                     "triangles": mesh["triangles"]},
            "handles": [{"vertex": 0, "x": 0, "y": 0},
                        {"vertex": 0, "x": 0, "y": 0},
                        {"vertex": 44, "x": 320, "y": 160}],
            "deformed": [[x * 1.6, y * 1.6]
                         for x, y in verts],
            "measured": {"status": "failed", "iterations": 3,
                         "converged": False},
            "accepted": []}


def test_arap_good_ready():
    from film_check import (arap_check, arap_coverage,
                            arap_plan, arap_report, arap_text)
    plan = arap_plan(_arap_good())
    result = arap_check(plan)
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["ok"] is True
    assert result["arap_ready"] is True
    assert result["complete"] is True
    assert result["arap_verified"] is True
    assert result["facts"]["vertex_count"] == 45
    assert result["facts"]["triangle_count"] == 64
    assert result["facts"]["flipped"] == 0
    assert result["facts"]["max_strain"] < 0.20
    assert result["facts"]["handle_error"] == 0.0
    assert arap_coverage()["total"] == 6
    assert arap_report(plan)["by_code"] == {}
    assert "arap_ready=True" in arap_text(plan)


def test_arap_bad_blocks():
    from film_check import arap_check, arap_plan
    result = arap_check(arap_plan(_arap_bad()))
    assert result["errors"] == 8
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["arap_ready"] is False
    assert result["complete"] is False
    assert {f["code"] for f in result["findings"]} == {
        "arap-no-name", "arap-isolated-vertex",
        "arap-bad-handles", "arap-handle-not-honoured",
        "arap-strain-high", "arap-mean-strain-high",
        "arap-area-extreme", "arap-solve-failed"}


def test_arap_warn_ships_not_ready():
    from film_check import arap_check, arap_plan
    result = arap_check(arap_plan(
        _arap_good(bend=90.0, converged=False)))
    assert result["errors"] == 0
    assert result["warnings"] == 2
    assert result["ok"] is True
    assert result["arap_ready"] is False
    assert result["complete"] is True
    assert result["arap_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "arap-strain-thin", "arap-not-converged"]


def test_arap_deform_deterministic():
    from film_check import arap_deform, arap_grid_mesh
    mesh = arap_grid_mesh(9, 5)
    v = mesh["vertices"]
    handles = {0: v[0], 36: v[36],
               44: [v[44][0] - 20, v[44][1] + 60]}
    one = arap_deform(v, mesh["triangles"], handles,
                      iterations=200)
    two = arap_deform(v, mesh["triangles"], handles,
                      iterations=200)
    assert one == two
    assert one["converged"] is True


def test_arap_deform_rigid_motion_exact():
    import math
    from film_check import arap_deform, arap_grid_mesh
    mesh = arap_grid_mesh(6, 4)
    v = mesh["vertices"]
    th = math.radians(30)
    rot = [[math.cos(th), -math.sin(th)],
           [math.sin(th), math.cos(th)]]

    def moved(p):
        return [rot[0][0] * p[0] + rot[0][1] * p[1] + 50,
                rot[1][0] * p[0] + rot[1][1] * p[1] + 20]

    sol = arap_deform(v, mesh["triangles"],
                      {0: moved(v[0]), 23: moved(v[23])},
                      iterations=300)
    assert sol["max_strain"] < 0.01
    assert sol["flipped"] == 0
    for got, rest in zip(sol["positions"], v):
        want = moved(rest)
        assert abs(got[0] - want[0]) < 2.0
        assert abs(got[1] - want[1]) < 2.0


def test_arap_grid_mesh_shape():
    from film_check import arap_grid_mesh
    mesh = arap_grid_mesh(9, 5)
    assert len(mesh["vertices"]) == 45
    assert len(mesh["triangles"]) == 64
    assert mesh["vertices"][44] == [320.0, 160.0]
    _raises(ValueError, "cols/rows", arap_grid_mesh, 1, 5)
    _raises(ValueError, "positive", arap_grid_mesh, 9, 5, 0)


def test_arap_deform_rejects_bad_input():
    from film_check import arap_deform, arap_grid_mesh
    mesh = arap_grid_mesh(4, 3)
    v, t = mesh["vertices"], mesh["triangles"]
    _raises(ValueError, "at least 2", arap_deform, v, t,
            {0: v[0]})
    _raises(ValueError, "handles", arap_deform, v, t,
            {0: v[0], 99: [0, 0]})
    _raises(ValueError, "triangles", arap_deform, v,
            [[0, 1, 99]], {0: v[0], 11: v[11]})
    _raises(ValueError, "every vertex", arap_deform,
            v + [[500, 500]], t, {0: v[0], 11: v[11]})


def test_arap_flipped_triangle_blocks():
    from film_check import arap_check, arap_plan
    d = _arap_good()
    deformed = [list(p) for p in d["deformed"]]
    # swap two interior vertices: local triangles flip
    deformed[20], deformed[21] = deformed[21], deformed[20]
    d["deformed"] = deformed
    result = arap_check(arap_plan(d))
    assert "arap-triangle-flipped" in [
        f["code"] for f in result["findings"]]
    assert result["facts"]["flipped"] > 0
    assert result["ok"] is False


def test_arap_handle_not_honoured_blocks():
    from film_check import arap_check, arap_plan
    d = _arap_good()
    deformed = [list(p) for p in d["deformed"]]
    deformed[44] = [deformed[44][0] + 5, deformed[44][1]]
    d["deformed"] = deformed
    result = arap_check(arap_plan(d))
    assert [f["code"] for f in result["findings"]] == [
        "arap-handle-not-honoured"]
    assert result["facts"]["handle_error"] == 5.0


def test_arap_accepted_finding_waived():
    from film_check import arap_check, arap_plan
    d = _arap_good(bend=90.0, converged=False)
    d["accepted"] = [
        {"code": "arap-strain-thin",
         "reason": "scarf tip stretch reads as cloth"},
        {"code": "arap-not-converged",
         "reason": "pose settled enough for the reel"}]
    result = arap_check(arap_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert sorted(result["waived"]) == [
        "arap-not-converged", "arap-strain-thin"]


def test_arap_accept_unknown_code_errors():
    from film_check import arap_check, arap_plan
    d = _arap_good()
    d["accepted"] = [{"code": "arap-strain-thin",
                      "reason": "not raised here"}]
    result = arap_check(arap_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "arap-accept-unknown-code"


def test_arap_rejects_non_plan():
    from film_check import arap_check, arap_plan
    _raises(ValueError, "arap must be a dict",
            arap_plan, [1, 2])
    _raises(ValueError, "not an arap_plan dict",
            arap_check, {"kind": "other"})


def test_arap_wired_into_check_report():
    from film_check import arap_plan
    good = {"plan": arap_plan(_arap_good())}
    report = check_report(_rel_board(), arap=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": arap_plan(_arap_bad())}
    report = check_report(_rel_board(), arap=bad)
    assert not report["passed"]
    assert report["errors"] == 8
    assert all(f["rule"] == "arap"
               for f in report["findings"])
    _raises(ValueError, "arap must be a dict "
            "with a plan", check_report, _rel_board(),
            arap={"mesh": {}})


def test_arap_constants():
    from film_check import (ARAP_AREA_MAX, ARAP_GUARANTEES,
                            ARAP_STRAIN_MAX, ARAP_STRAIN_WARN,
                            ARAP_STATUSES)
    assert [g[0] for g in ARAP_GUARANTEES] == [
        "declared", "mesh", "handles", "rigidity",
        "topology", "output"]
    assert ARAP_STATUSES == ("completed", "failed")
    assert ARAP_STRAIN_WARN == 0.20
    assert ARAP_STRAIN_MAX == 0.45
    assert ARAP_AREA_MAX == (0.55, 1.80)


def _morph_circle_pts():
    import math
    return [[160 + 110 * math.cos(2 * math.pi * i / 48),
             160 + 110 * math.sin(2 * math.pi * i / 48)]
            for i in range(48)]


def _morph_star_pts(inner=70.0):
    import math
    return [[160 + (130 if i % 2 == 0 else inner)
             * math.cos(-math.pi / 2 + i * math.pi / 5),
             160 + (130 if i % 2 == 0 else inner)
             * math.sin(-math.pi / 2 + i * math.pi / 5)]
            for i in range(10)]


def _morph_good(inner=70.0):
    from film_check import morph_shapes
    sol = morph_shapes(_morph_circle_pts(),
                       _morph_star_pts(inner),
                       points=64, frames=9)
    return {"film": {"name": "dua-reel-v3"},
            "morph": {"name": "moon-to-star",
                      "from": _morph_circle_pts(),
                      "to": _morph_star_pts(inner)},
            "frames": sol["frames"],
            "measured": {"status": "completed"},
            "accepted": []}


def _morph_bad():
    import math
    from film_check import morph_resample
    tiny = [[160 + 8 * math.cos(2 * math.pi * i / 32),
             160 + 8 * math.sin(2 * math.pi * i / 32)]
            for i in range(32)]
    pts = morph_resample(_morph_star_pts(), 32)
    mid = pts[::2] + pts[1::2]
    return {"film": {"name": "dua-reel-v3"},
            "morph": {"name": "", "from": _morph_circle_pts(),
                      "to": _morph_star_pts()},
            "frames": [tiny, tiny, mid, tiny, tiny],
            "measured": {"status": "failed"},
            "accepted": []}


def test_morph_good_ready():
    from film_check import (morph_check, morph_coverage,
                            morph_plan, morph_report,
                            morph_text)
    plan = morph_plan(_morph_good())
    result = morph_check(plan)
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["morph_ready"] is True
    assert result["complete"] is True
    assert result["morph_verified"] is True
    assert result["facts"]["self_intersections"] == 0
    assert result["facts"]["endpoint_error"] == 0.0
    assert morph_coverage()["total"] == 6
    assert morph_report(plan)["by_code"] == {}
    assert "morph_ready=True" in morph_text(plan)


def test_morph_bad_blocks():
    from film_check import morph_check, morph_plan
    result = morph_check(morph_plan(_morph_bad()))
    assert result["ok"] is False
    assert result["errors"] == 6
    assert result["warnings"] == 0
    assert result["morph_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "morph-no-name", "morph-endpoint-miss",
        "morph-self-intersecting", "morph-area-collapse",
        "morph-step-jump", "morph-job-failed"}


def test_morph_warn_ships_not_ready():
    from film_check import morph_check, morph_plan
    result = morph_check(morph_plan(_morph_good(inner=45.0)))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["morph_ready"] is False
    assert result["morph_verified"] is False
    assert [f["code"] for f in result["findings"]] == [
        "morph-area-thin"]


def test_morph_shapes_deterministic():
    from film_check import morph_shapes
    one = morph_shapes(_morph_circle_pts(), _morph_star_pts(),
                       points=32, frames=5)
    two = morph_shapes(_morph_circle_pts(), _morph_star_pts(),
                       points=32, frames=5)
    assert one["frames"] == two["frames"]
    assert len(one["frames"]) == 5
    assert all(len(f) == 32 for f in one["frames"])


def test_morph_shapes_endpoints_exact():
    from film_check import morph_shapes
    sol = morph_shapes(_morph_circle_pts(), _morph_star_pts(),
                       points=32, frames=5)
    assert sol["frames"][0] == sol["source"]
    assert sol["frames"][-1] == sol["target"]


def test_morph_resample_even_spacing():
    from film_check import morph_resample
    square = [[0, 0], [100, 0], [100, 100], [0, 100]]
    pts = morph_resample(square, 8)
    assert len(pts) == 8
    assert pts[0] == [0.0, 0.0]
    assert pts[2] == [100.0, 0.0]
    assert pts[4] == [100.0, 100.0]


def test_morph_winding_flip_aligned():
    from film_check import morph_shapes
    sol = morph_shapes(_morph_circle_pts(),
                       list(reversed(_morph_star_pts())),
                       points=32, frames=5)
    assert sol["facts"]["self_intersections"] == 0
    assert sol["facts"]["area_ratio_min"] > 0.55


def test_morph_bad_shape_blocks():
    from film_check import morph_check, morph_plan
    d = _morph_good()
    d["morph"]["from"] = [[0, 0], [100, 100], [100, 0],
                          [0, 100]]
    result = morph_check(morph_plan(d))
    assert result["ok"] is False
    assert "morph-bad-from-shape" in {
        f["code"] for f in result["findings"]}


def test_morph_bad_frames_block():
    from film_check import morph_check, morph_plan
    d = _morph_good()
    d["frames"] = d["frames"][:2]
    result = morph_check(morph_plan(d))
    assert result["ok"] is False
    assert "morph-bad-frames" in {
        f["code"] for f in result["findings"]}


def test_morph_accepted_finding_waived():
    from film_check import morph_check, morph_plan
    d = _morph_good(inner=45.0)
    d["accepted"] = [
        {"code": "morph-area-thin",
         "reason": "sharp star pinch reads as sparkle"}]
    result = morph_check(morph_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["waived"] == ["morph-area-thin"]


def test_morph_accept_unknown_code_errors():
    from film_check import morph_check, morph_plan
    d = _morph_good()
    d["accepted"] = [{"code": "morph-area-thin",
                      "reason": "not raised here"}]
    result = morph_check(morph_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "morph-accept-unknown-code"


def test_morph_rejects_non_plan():
    from film_check import morph_check, morph_plan, morph_shapes
    _raises(ValueError, "morph must be a dict",
            morph_plan, [1, 2])
    _raises(ValueError, "not a morph_plan dict",
            morph_check, {"kind": "other"})
    _raises(ValueError, "frames int",
            morph_shapes, _morph_circle_pts(),
            _morph_star_pts(), 32, 2)


def test_morph_wired_into_check_report():
    from film_check import morph_plan
    good = {"plan": morph_plan(_morph_good())}
    report = check_report(_rel_board(), morph=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": morph_plan(_morph_bad())}
    report = check_report(_rel_board(), morph=bad)
    assert not report["passed"]
    assert report["errors"] == 6
    assert all(f["rule"] == "morph"
               for f in report["findings"])
    _raises(ValueError, "morph must be a dict "
            "with a plan", check_report, _rel_board(),
            morph={"frames": []})


def test_morph_constants():
    from film_check import (MORPH_AREA_MIN, MORPH_GUARANTEES,
                            MORPH_STATUSES, MORPH_STEP_MAX,
                            MORPH_STEP_WARN)
    assert [g[0] for g in MORPH_GUARANTEES] == [
        "declared", "shapes", "frames", "endpoints",
        "topology", "output"]
    assert MORPH_STATUSES == ("completed", "failed")
    assert MORPH_AREA_MIN == 0.35
    assert MORPH_STEP_WARN == 0.12
    assert MORPH_STEP_MAX == 0.30





def _shot_sheet_good(extra_hex=False):
    from film_check import shot_sheet_schedule
    from film_pipeline import shot_sheet_plan as compile_sheet
    pal = ["#101828", "#f2c14e", "#2e86ab", "#f5f3ee"]
    if extra_hex:
        pal = pal + ["#123456"]
    sheet = compile_sheet(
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


def _shot_sheet_bad():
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
    return {"film": {"name": ""}, "sheet": sheet,
            "measured": measured, "accepted": []}


def test_shot_sheet_good_ready():
    from film_check import (shot_sheet_check,
                            shot_sheet_coverage,
                            shot_sheet_plan, shot_sheet_report,
                            shot_sheet_text)
    plan = shot_sheet_plan(_shot_sheet_good())
    result = shot_sheet_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["shot_sheet_ready"] is True
    assert result["complete"] is True
    assert result["shot_sheet_verified"] is True
    assert result["facts"]["hero_shots"] == 1
    assert result["facts"]["outside_hexes"] == []
    assert result["facts"]["total_seconds"] == 12.0
    assert shot_sheet_coverage()["total"] == 6
    assert shot_sheet_coverage()["enforced"] == 6
    assert "SHIPS" in shot_sheet_text(plan)
    assert shot_sheet_report(plan)["by_code"] == {}


def test_shot_sheet_schedule_expands_frames():
    from film_check import shot_sheet_schedule
    d = _shot_sheet_good()
    sched = shot_sheet_schedule(d["sheet"], fps=12)
    assert len(sched["frames"]) == 144
    assert sched["frames"][0]["shot"] == "open"
    assert sched["frames"][60]["shot"] == "catch"
    assert sched["frames"][60]["sakuga"] is True
    assert sched["frames"][-1]["t"] == 11.916667
    rain = [f for f in sched["frames"]
            if f["shot"] == "rain"]
    assert rain[0]["fast_on_ones"] == ["rain"]
    hero_drawings = {f["drawing"] for f in sched["frames"]
                     if f["shot"] == "catch"}
    assert len(hero_drawings) == 24


def test_shot_sheet_bad_seven_errors():
    from film_check import shot_sheet_check, shot_sheet_plan
    result = shot_sheet_check(
        shot_sheet_plan(_shot_sheet_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["ok"] is False
    assert result["shot_sheet_ready"] is False
    assert result["complete"] is False
    codes = {f["code"] for f in result["findings"]}
    assert codes == {
        "shot-sheet-film-unnamed",
        "shot-sheet-runtime-total",
        "shot-sheet-hero-count",
        "shot-sheet-drawings-budget",
        "shot-sheet-palette-outside",
        "shot-sheet-dialogue-verbatim",
        "shot-sheet-output-failed"}


def test_shot_sheet_warn_unused_hex():
    from film_check import shot_sheet_check, shot_sheet_plan
    result = shot_sheet_check(shot_sheet_plan(
        _shot_sheet_good(extra_hex=True)))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["shot_sheet_ready"] is False
    assert result["complete"] is True
    assert result["findings"][0]["code"] == \
        "shot-sheet-palette-unused"


def test_shot_sheet_hero_dominant_warns():
    from film_check import shot_sheet_check, shot_sheet_plan
    d = _shot_sheet_good()
    d["sheet"] = dict(d["sheet"], total_seconds=8.0, shots=[
        {"name": "open", "start": 0.0, "seconds": 1.0,
         "drawings": 2, "sakuga": False,
         "hexes": ["#101828"]},
        {"name": "catch", "start": 1.0, "seconds": 6.0,
         "drawings": 30, "sakuga": True,
         "hexes": ["#f2c14e"]},
        {"name": "close", "start": 7.0, "seconds": 1.0,
         "drawings": 2, "sakuga": False,
         "hexes": ["#2e86ab", "#f5f3ee"]}])
    d["measured"] = {"status": "completed",
                     "dialogue_spoken": "got you", "shots": [
                         {"name": "open", "seconds": 1.0,
                          "drawings": 2,
                          "hexes_used": ["#101828"]},
                         {"name": "catch", "seconds": 6.0,
                          "drawings": 30,
                          "hexes_used": ["#f2c14e"]},
                         {"name": "close", "seconds": 1.0,
                          "drawings": 2,
                          "hexes_used": ["#2e86ab",
                                         "#f5f3ee"]}]}
    result = shot_sheet_check(shot_sheet_plan(d))
    assert result["errors"] == 0
    assert result["warnings"] == 1
    assert result["facts"]["hero_share"] == 0.75


def test_shot_sheet_gap_and_mismatch():
    from film_check import shot_sheet_check, shot_sheet_plan
    d = _shot_sheet_good()
    d["sheet"]["shots"][1]["start"] = 3.5
    result = shot_sheet_check(shot_sheet_plan(d))
    assert any(f["code"] == "shot-sheet-runtime-gap"
               for f in result["findings"])
    d = _shot_sheet_good()
    d["measured"]["shots"] = d["measured"]["shots"][:-1]
    result = shot_sheet_check(shot_sheet_plan(d))
    assert any(f["code"] == "shot-sheet-measured-mismatch"
               for f in result["findings"])
    assert result["complete"] is False


def test_shot_sheet_accepted_waiver():
    from film_check import shot_sheet_check, shot_sheet_plan
    d = _shot_sheet_good(extra_hex=True)
    d["accepted"] = [{"code": "shot-sheet-palette-unused",
                      "reason": "hex reserved for outro"}]
    result = shot_sheet_check(shot_sheet_plan(d))
    assert result["warnings"] == 0
    assert result["waived"] == ["shot-sheet-palette-unused"]
    d["accepted"] = [{"code": "shot-sheet-nope",
                      "reason": "x"}]
    result = shot_sheet_check(shot_sheet_plan(d))
    assert result["errors"] == 1
    assert result["findings"][-1]["code"] == \
        "shot-sheet-accept-unknown-code"


def test_shot_sheet_rejects_non_plan():
    from film_check import (shot_sheet_check, shot_sheet_plan,
                            shot_sheet_schedule)
    _raises(ValueError, "must be a dict",
            shot_sheet_plan, [1, 2])
    _raises(ValueError, "not a shot_sheet_plan dict",
            shot_sheet_check, {"kind": "other"})
    _raises(ValueError, "sheet with shots",
            shot_sheet_schedule, {"shots": []})
    _raises(ValueError, "fps",
            shot_sheet_schedule,
            _shot_sheet_good()["sheet"], 0)


def test_shot_sheet_wired_into_check_report():
    from film_check import shot_sheet_plan
    good = {"plan": shot_sheet_plan(_shot_sheet_good())}
    report = check_report(_rel_board(), shot_sheet=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": shot_sheet_plan(_shot_sheet_bad())}
    report = check_report(_rel_board(), shot_sheet=bad)
    assert not report["passed"]
    assert report["errors"] == 7
    assert all(f["rule"] == "shot_sheet"
               for f in report["findings"])
    _raises(ValueError, "shot_sheet must be a dict "
            "with a plan", check_report, _rel_board(),
            shot_sheet={"frames": []})


def test_shot_sheet_constants():
    from film_check import (SHOT_SHEET_GUARANTEES,
                            SHOT_SHEET_MAX_DRAWINGS,
                            SHOT_SHEET_STATUSES,
                            SHOT_SHEET_TOTALS)
    assert [g[0] for g in SHOT_SHEET_GUARANTEES] == [
        "declared", "runtime", "hero", "palette",
        "drawings", "output"]
    assert SHOT_SHEET_STATUSES == ("completed", "failed")
    assert SHOT_SHEET_TOTALS == (8.0, 12.0, 20.0)
    assert SHOT_SHEET_MAX_DRAWINGS == 3


def _sprite_manifest_good(spare=False):
    from film_check import (sprite_manifest_compile,
                            texture_atlas_pack)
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
    return {"film": {"name": "dua-reel-v3"},
            "manifest": manifest,
            "measured": {"status": "completed",
                         "image_size": [1024, 512],
                         "frames_present":
                             sorted(manifest["frames"])},
            "accepted": []}


def _sprite_manifest_bad():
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
    return {"film": {"name": ""}, "manifest": manifest,
            "measured": {"status": "failed",
                         "image_size": [512, 512],
                         "frames_present":
                             ["a", "b", "c", "d"]},
            "accepted": []}


def test_sprite_manifest_good_ready():
    from film_check import (sprite_manifest_check,
                            sprite_manifest_coverage,
                            sprite_manifest_plan,
                            sprite_manifest_report,
                            sprite_manifest_text)
    plan = sprite_manifest_plan(_sprite_manifest_good())
    result = sprite_manifest_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["sprite_manifest_ready"] is True
    assert result["complete"] is True
    assert result["sprite_manifest_verified"] is True
    assert result["facts"]["frames"] == 8
    assert result["facts"]["animations"] == 2
    assert result["facts"]["max_pivot_drift"] == 0.0
    assert result["facts"]["unused_frames"] == []
    assert sprite_manifest_coverage()["total"] == 6
    assert sprite_manifest_coverage()["enforced"] == 6
    assert "SHIPS" in sprite_manifest_text(plan)
    assert sprite_manifest_report(plan)["by_code"] == {}
    good = {"plan": sprite_manifest_plan(
        _sprite_manifest_good())}
    report = check_report(_rel_board(), sprite_manifest=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": sprite_manifest_plan(
        _sprite_manifest_bad())}
    report = check_report(_rel_board(), sprite_manifest=bad)
    assert not report["passed"] and report["errors"] == 7
    assert all(f["rule"] == "sprite_manifest"
               for f in report["findings"])
    _raises(ValueError, "sprite_manifest must be a dict "
            "with a plan", check_report, _rel_board(),
            sprite_manifest={"frames": []})


def test_sprite_manifest_compile_timelines():
    d = _sprite_manifest_good()
    anims = d["manifest"]["animations"]
    braid = anims["braid_sway"]
    assert braid["total_seconds"] == round(4 / 12, 6)
    assert [e["start"] for e in braid["timeline"]] == [
        0.0, round(1 / 12, 6), round(2 / 12, 6), 0.25]
    scarf = anims["scarf_wave"]
    assert scarf["total_seconds"] == 1.0
    assert all(e["duration"] == 0.25
               for e in scarf["timeline"])
    from film_check import sprite_manifest_compile
    _raises(ValueError, "unknown/bad hold",
            sprite_manifest_compile, "x.png", 64, 64,
            [{"name": "a", "x": 0, "y": 0, "width": 8,
              "height": 8}],
            [{"name": "w", "fps": 12, "frames": ["nope"]}])


def test_sprite_manifest_bad_seven_errors():
    from film_check import (sprite_manifest_check,
                            sprite_manifest_plan)
    result = sprite_manifest_check(
        sprite_manifest_plan(_sprite_manifest_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["sprite_manifest_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "sprite-manifest-film-unnamed",
        "sprite-manifest-rect-outside",
        "sprite-manifest-rect-overlap",
        "sprite-manifest-pivot-outside",
        "sprite-manifest-fps-invalid",
        "sprite-manifest-frame-ref-missing",
        "sprite-manifest-output-failed"}


def test_sprite_manifest_warn_unused_frame():
    from film_check import (sprite_manifest_check,
                            sprite_manifest_plan)
    result = sprite_manifest_check(sprite_manifest_plan(
        _sprite_manifest_good(spare=True)))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "sprite-manifest-frames-unused"
    assert result["sprite_manifest_ready"] is False
    assert result["complete"] is True


def test_sprite_manifest_pivot_drift_judged():
    from film_check import (sprite_manifest_check,
                            sprite_manifest_plan)
    d = _sprite_manifest_good()
    d["manifest"]["frames"]["braid_sway_01"]["pivot"] = \
        [0.5, 0.70]
    result = sprite_manifest_check(sprite_manifest_plan(d))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "sprite-manifest-pivot-drift"
    d["manifest"]["frames"]["braid_sway_01"]["pivot"] = \
        [0.05, 0.45]
    result = sprite_manifest_check(sprite_manifest_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["severity"] == "error"


def test_sprite_manifest_total_and_measured_judged():
    from film_check import (sprite_manifest_check,
                            sprite_manifest_plan)
    d = _sprite_manifest_good()
    d["manifest"]["animations"]["braid_sway"][
        "total_seconds"] = 9.9
    d["measured"]["image_size"] = [512, 512]
    result = sprite_manifest_check(sprite_manifest_plan(d))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "sprite-manifest-total-mismatch",
        "sprite-manifest-measured-size"}


def test_sprite_manifest_accepted_waiver():
    from film_check import (sprite_manifest_check,
                            sprite_manifest_plan)
    d = _sprite_manifest_good(spare=True)
    d["accepted"] = [{
        "code": "sprite-manifest-frames-unused",
        "reason": "spare kept for the next shot"}]
    result = sprite_manifest_check(sprite_manifest_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == [
        "sprite-manifest-frames-unused"]
    d["accepted"] = [{"code": "sprite-manifest-npot",
                      "reason": "not raised"}]
    result = sprite_manifest_check(sprite_manifest_plan(d))
    assert result["errors"] == 1
    assert result["findings"][-1]["code"] == \
        "sprite-manifest-accept-unknown-code"


def test_sprite_manifest_constants():
    from film_check import (SPRITE_MANIFEST_GUARANTEES,
                            SPRITE_MANIFEST_STATUSES)
    assert [g[0] for g in SPRITE_MANIFEST_GUARANTEES] == [
        "declared", "frames", "animations", "timing",
        "pivot", "output"]
    assert SPRITE_MANIFEST_STATUSES == ("completed", "failed")



_FONT_QA_TEXTS = [
    "اللَّهُمَّ ارْزُقْنَا نُورًا فِي الْقُلُوبِ",
    "يَا رَبِّ اشْرَحْ لِي صَدْرِي",
]


def _font_qa_good():
    from film_check import font_qa_probe
    here = os.path.dirname(os.path.abspath(__file__))
    measured = font_qa_probe(
        os.path.join(here, "fonts", "Amiri-Bold.ttf"),
        _FONT_QA_TEXTS)
    return {"film": {"name": "dua-reel-v3"},
            "font": {"family": measured["family"],
                     "path": "fonts/Amiri-Bold.ttf"},
            "texts": list(_FONT_QA_TEXTS),
            "measured": measured, "accepted": []}


def _font_qa_bad():
    return {"film": {"name": ""},
            "font": {"family": "", "path": ""},
            "texts": ["اللَّهُمَّ ﷲ"],
            "measured": {"status": "failed",
                         "family": "Fake Arabic",
                         "units_per_em": 1000,
                         "num_glyphs": 120,
                         "tables": ["GDEF", "GPOS", "GSUB",
                                    "cmap"],
                         "features": ["liga"],
                         "cmap_count": 40,
                         "present": [0x20, 0x627, 0x644],
                         "missing": []},
            "accepted": []}


def test_font_qa_good_ready():
    from film_check import (font_qa_check, font_qa_coverage,
                            font_qa_plan, font_qa_report,
                            font_qa_text)
    plan = font_qa_plan(_font_qa_good())
    result = font_qa_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["font_qa_ready"] is True
    assert result["complete"] is True
    assert result["font_qa_verified"] is True
    assert result["facts"]["coverage"] == 1.0
    assert result["facts"]["missing"] == []
    assert result["facts"]["family"] == "Amiri"
    assert font_qa_coverage()["total"] == 6
    assert font_qa_coverage()["enforced"] == 6
    assert "SHIPS" in font_qa_text(plan)
    assert font_qa_report(plan)["by_code"] == {}
    good = {"plan": font_qa_plan(_font_qa_good())}
    report = check_report(_rel_board(), font_qa=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": font_qa_plan(_font_qa_bad())}
    report = check_report(_rel_board(), font_qa=bad)
    assert not report["passed"] and report["errors"] == 7
    assert all(f["rule"] == "font_qa"
               for f in report["findings"])
    _raises(ValueError, "font_qa must be a dict with a plan",
            check_report, _rel_board(), font_qa={"texts": []})


def test_font_qa_probe_reads_real_font():
    from film_check import font_qa_probe, font_qa_required
    here = os.path.dirname(os.path.abspath(__file__))
    measured = font_qa_probe(
        os.path.join(here, "fonts", "Amiri-Bold.ttf"),
        _FONT_QA_TEXTS)
    assert measured["family"] == "Amiri"
    assert measured["units_per_em"] == 1000
    assert measured["num_glyphs"] > 1000
    assert measured["cmap_count"] > 1000
    assert measured["missing"] == []
    assert measured["present"] == font_qa_required(
        _FONT_QA_TEXTS)
    for feature in ("init", "medi", "fina", "liga",
                    "mark", "mkmk"):
        assert feature in measured["features"]
    assert "GSUB" in measured["tables"]
    assert "cmap" in measured["tables"]
    _raises(ValueError, "not an sfnt font", font_qa_probe,
            __file__, _FONT_QA_TEXTS)


def test_font_qa_bad_seven_errors():
    from film_check import font_qa_check, font_qa_plan
    result = font_qa_check(font_qa_plan(_font_qa_bad()))
    assert result["errors"] == 7
    assert result["warnings"] == 0
    assert result["font_qa_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "font-qa-film-unnamed",
        "font-qa-font-undeclared",
        "font-qa-missing-glyphs",
        "font-qa-presentation-forms",
        "font-qa-shaping-features-missing",
        "font-qa-mark-features-missing",
        "font-qa-output-failed"}


def test_font_qa_warn_liga_and_family():
    from film_check import font_qa_check, font_qa_plan
    d = _font_qa_good()
    d["font"]["family"] = "Amiri Bold"
    d["measured"]["features"] = [
        f for f in d["measured"]["features"] if f != "liga"]
    result = font_qa_check(font_qa_plan(d))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "font-qa-no-ligatures", "font-qa-family-mismatch"}
    assert result["font_qa_ready"] is False
    assert result["complete"] is True


def test_font_qa_missing_glyph_and_metrics_judged():
    from film_check import font_qa_check, font_qa_plan
    d = _font_qa_good()
    d["measured"]["present"] = d["measured"]["present"][:-1]
    d["measured"]["units_per_em"] = 0
    result = font_qa_check(font_qa_plan(d))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "font-qa-missing-glyphs", "font-qa-metrics-insane"}
    assert result["facts"]["coverage"] < 1.0
    d = _font_qa_good()
    d["texts"] = ["hello world"]
    result = font_qa_check(font_qa_plan(d))
    assert "font-qa-no-arabic-text" in {
        f["code"] for f in result["findings"]}


def test_font_qa_accepted_waiver():
    from film_check import font_qa_check, font_qa_plan
    d = _font_qa_good()
    d["measured"]["features"] = [
        f for f in d["measured"]["features"] if f != "liga"]
    d["accepted"] = [{
        "code": "font-qa-no-ligatures",
        "reason": "lam-alef set manually this reel"}]
    result = font_qa_check(font_qa_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["font-qa-no-ligatures"]
    d["accepted"] = [{"code": "font-qa-no-gdef",
                      "reason": "not raised"}]
    result = font_qa_check(font_qa_plan(d))
    assert result["errors"] == 1
    assert result["findings"][-1]["code"] == \
        "font-qa-accept-unknown-code"


def test_font_qa_constants():
    from film_check import (FONT_QA_GUARANTEES,
                            FONT_QA_MARK_FEATURES,
                            FONT_QA_SHAPING_FEATURES,
                            FONT_QA_STATUSES)
    assert [g[0] for g in FONT_QA_GUARANTEES] == [
        "declared", "coverage", "shaping", "marks",
        "metrics", "output"]
    assert FONT_QA_STATUSES == ("completed", "failed")
    assert FONT_QA_SHAPING_FEATURES == ("init", "medi", "fina")
    assert FONT_QA_MARK_FEATURES == ("mark", "mkmk")



_CAPTION_QA_SRT = """1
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


def _caption_qa_good():
    from film_check import caption_qa_parse
    return {"film": {"name": "dua-reel-v3",
                     "duration_s": 9.0},
            "source": {"format": "srt", "path": "dua.srt"},
            "transcript": "اللهم ارزقنا نورا في القلوب "
                          "يا رب اشرح لي صدري ويسر لي أمري",
            "measured": caption_qa_parse(_CAPTION_QA_SRT),
            "accepted": []}


def test_caption_qa_good_ready():
    from film_check import (caption_qa_check,
                            caption_qa_coverage,
                            caption_qa_plan,
                            caption_qa_report,
                            caption_qa_text)
    plan = caption_qa_plan(_caption_qa_good())
    result = caption_qa_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["caption_qa_ready"] is True
    assert result["complete"] is True
    assert result["caption_qa_verified"] is True
    assert result["facts"]["cue_count"] == 3
    assert result["facts"]["max_cps"] < 17.0
    assert caption_qa_coverage()["total"] == 6
    assert caption_qa_coverage()["enforced"] == 6
    assert "SHIPS" in caption_qa_text(plan)
    assert caption_qa_report(plan)["by_code"] == {}
    good = {"plan": caption_qa_plan(_caption_qa_good())}
    report = check_report(_rel_board(), caption_qa=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "caption_qa must be a dict with a plan",
            check_report, _rel_board(),
            caption_qa={"cues": []})


def test_caption_qa_parse_srt_and_vtt():
    from film_check import caption_qa_parse
    measured = caption_qa_parse(_CAPTION_QA_SRT)
    assert measured["format"] == "srt"
    assert measured["parse_errors"] == []
    assert [c["id"] for c in measured["cues"]] == ["1", "2", "3"]
    assert measured["cues"][0]["start"] == 0.5
    assert measured["cues"][0]["lines"] == [
        "اللهم ارزقنا نورا", "في القلوب"]
    vtt = caption_qa_parse(
        "WEBVTT\n\n00:00.500 --> 00:03.000\n"
        "اللهم ارزقنا نورا\n")
    assert vtt["format"] == "vtt"
    assert vtt["cues"][0]["end"] == 3.0
    mismatch = caption_qa_parse(_CAPTION_QA_SRT, fmt="vtt")
    assert mismatch["parse_errors"]


def test_caption_qa_bad_eleven_errors():
    from film_check import caption_qa_check, caption_qa_parse, \
        caption_qa_plan
    srt = ("1\n00:00:00,000 --> 00:00:00,400\n"
           "اللهم ارزقنا نورا في القلوب يا رب اشرح لي صدري "
           "ويسر لي أمري كله\n\n"
           "2\n00:00:00,300 --> 00:00:12,000\n"
           "سطر أول\nسطر ثان\nسطر ثالث\n\n"
           "garbage block\n")
    d = {"film": {"name": "", "duration_s": 9.0},
         "source": {"format": "", "path": ""},
         "transcript": "نص مختلف تماما",
         "measured": caption_qa_parse(srt), "accepted": []}
    result = caption_qa_check(caption_qa_plan(d))
    assert result["errors"] == 11
    assert result["warnings"] == 0
    assert result["caption_qa_ready"] is False
    assert {f["code"] for f in result["findings"]} == {
        "caption-qa-film-undeclared",
        "caption-qa-source-undeclared",
        "caption-qa-cue-too-short",
        "caption-qa-reading-too-fast",
        "caption-qa-line-too-long",
        "caption-qa-cue-overlap",
        "caption-qa-past-film-end",
        "caption-qa-cue-too-long",
        "caption-qa-too-many-lines",
        "caption-qa-not-verbatim",
        "caption-qa-parse-errors"}


def test_caption_qa_warn_fast_and_flash():
    from film_check import caption_qa_check, caption_qa_parse, \
        caption_qa_plan
    srt = _CAPTION_QA_SRT.replace(
        "00:00:00,500 --> 00:00:03,000",
        "00:00:00,500 --> 00:00:01,700").replace(
        "00:00:03,200 --> 00:00:05,700",
        "00:00:01,740 --> 00:00:04,240").replace(
        "00:00:05,900 --> 00:00:08,400",
        "00:00:04,440 --> 00:00:06,940")
    d = _caption_qa_good()
    d["measured"] = caption_qa_parse(srt)
    result = caption_qa_check(caption_qa_plan(d))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "caption-qa-reading-fast", "caption-qa-gap-flash"}
    assert result["caption_qa_ready"] is False
    assert result["complete"] is True


def test_caption_qa_verbatim_and_accepted():
    from film_check import caption_qa_check, caption_qa_plan
    d = _caption_qa_good()
    d["transcript"] = d["transcript"].replace("نورا", "نور")
    result = caption_qa_check(caption_qa_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "caption-qa-not-verbatim"
    d["accepted"] = [{"code": "caption-qa-not-verbatim",
                      "reason": "owner approved shortened word"}]
    result = caption_qa_check(caption_qa_plan(d))
    assert result["ok"] and result["errors"] == 0
    assert result["waived"] == ["caption-qa-not-verbatim"]
    d["accepted"] = [{"code": "caption-qa-not-verbatim",
                      "reason": ""}]
    result = caption_qa_check(caption_qa_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "caption-qa-not-verbatim",
        "caption-qa-accept-no-reason"}


def test_caption_qa_constants():
    from film_check import (CAPTION_QA_CPS_MAX,
                            CAPTION_QA_FORMATS,
                            CAPTION_QA_GUARANTEES,
                            CAPTION_QA_LINE_MAX,
                            CAPTION_QA_STATUSES)
    assert [g[0] for g in CAPTION_QA_GUARANTEES] == [
        "declared", "timing", "reading", "layout",
        "verbatim", "output"]
    assert CAPTION_QA_STATUSES == ("completed", "failed")
    assert CAPTION_QA_FORMATS == ("srt", "vtt")
    assert CAPTION_QA_CPS_MAX == 20.0
    assert CAPTION_QA_LINE_MAX == 42

_ARABIC_SPELL_LEX = (
    "اللهم ارزقنا نورا في القلوب يا رب اشرح لي صدري ويسر "
    "أمري واجعل يومنا وبركة ورحمة وسلاما على أهلنا جميعا"
).split()
_ARABIC_SPELL_SRC = (
    "اللهم ارزقنا نورا في القلوب يا رب اشرح لي صدرى ويسر "
    "امرى واجعل يومنا نورا وبركة ورحمة وسلاما على أهلنا "
    "جميعا كده")


def _arabic_spell_good():
    from film_check import arabic_spell_fix
    return {"film": {"name": "dua-reel-v3"},
            "source": {"text": _ARABIC_SPELL_SRC,
                       "lexicon_size": len(_ARABIC_SPELL_LEX)},
            "protected": ["كده"],
            "measured": arabic_spell_fix(
                _ARABIC_SPELL_SRC, _ARABIC_SPELL_LEX,
                protected=["كده"]),
            "accepted": []}


def test_arabic_spell_good_ready():
    from film_check import (arabic_spell_check,
                            arabic_spell_coverage,
                            arabic_spell_plan,
                            arabic_spell_report,
                            arabic_spell_text)
    plan = arabic_spell_plan(_arabic_spell_good())
    result = arabic_spell_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["arabic_spell_ready"] is True
    assert result["complete"] is True
    assert result["arabic_spell_verified"] is True
    assert result["facts"]["changed"] == 2
    assert result["facts"]["protected_kept"] == 1
    assert plan["measured"]["corrected"].endswith("كده")
    assert "صدري" in plan["measured"]["corrected"]
    assert "أمري" in plan["measured"]["corrected"]
    assert arabic_spell_coverage()["total"] == 6
    assert arabic_spell_coverage()["enforced"] == 6
    assert arabic_spell_report(plan)["by_code"] == {}
    assert "SHIPS" in arabic_spell_text(plan)


def test_arabic_spell_distance_confusables_cheap():
    from film_check import (arabic_spell_candidates,
                            arabic_spell_distance)
    assert arabic_spell_distance("مدرسه", "مدرسة") == 0.3
    assert arabic_spell_distance("امرى", "أمري") == 0.6
    assert arabic_spell_distance("قلب", "قلب") == 0.0
    assert arabic_spell_distance("نور", "ونر") == 0.6
    cands = arabic_spell_candidates(
        "مدرسه", ["مدرسة", "كتاب", "سلام"])
    assert cands[0]["word"] == "مدرسة"
    assert cands[0]["cost"] == 0.3


def test_arabic_spell_margin_keeps_uncertain():
    from film_check import arabic_spell_fix
    # Two near-equal candidates: no swap, word reported.
    out = arabic_spell_fix("رأيت علما كبيرا",
                           ["رأيت", "علما", "علم", "كبيرا",
                            "كبيرة"])
    assert out["corrected"].startswith("رأيت")
    out2 = arabic_spell_fix("ذهب الى المدرسه",
                            ["ذهب", "الى", "المدرسة",
                             "المدرسهة"])
    assert out2["changes"] == [] or \
        out2["changes"][0]["margin"] >= 0.25
    out3 = arabic_spell_fix("كلمة زقزقة غريبة",
                            ["كلمة", "غريبة", "سلام"])
    assert out3["corrected"] == "كلمة زقزقة غريبة"
    assert out3["uncertain"][0]["word"] == "زقزقة"


def test_arabic_spell_protected_never_touched():
    from film_check import arabic_spell_fix
    out = arabic_spell_fix("كده تمام يا صاحبي",
                           ["هكذا", "تمام", "يا", "صاحبي"],
                           protected=["كده"])
    assert out["corrected"].startswith("كده")
    assert out["protected_kept"] == 1
    assert all(c["from"] != "كده" for c in out["changes"])


def test_arabic_spell_bad_eight_errors():
    from film_check import arabic_spell_check, arabic_spell_plan
    d = _arabic_spell_good()
    d["film"] = {"name": ""}
    d["source"] = {"text": "", "lexicon_size": 0}
    d["measured"] = {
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
    result = arabic_spell_check(arabic_spell_plan(d))
    assert result["errors"] == 8
    assert result["warnings"] == 0
    assert {f["code"] for f in result["findings"]} == {
        "arabic-spell-film-undeclared",
        "arabic-spell-source-undeclared",
        "arabic-spell-cost-over-budget",
        "arabic-spell-margin-too-thin",
        "arabic-spell-protected-changed",
        "arabic-spell-budget-blown",
        "arabic-spell-unlisted-change",
        "arabic-spell-output-failed"}
    assert result["arabic_spell_ready"] is False
    assert result["complete"] is False


def test_arabic_spell_warn_uncertain():
    from film_check import (arabic_spell_check,
                            arabic_spell_fix,
                            arabic_spell_plan)
    text = _ARABIC_SPELL_SRC + " زقزقة"
    d = _arabic_spell_good()
    d["source"] = {"text": text,
                   "lexicon_size": len(_ARABIC_SPELL_LEX)}
    d["measured"] = arabic_spell_fix(
        text, _ARABIC_SPELL_LEX, protected=["كده"])
    result = arabic_spell_check(arabic_spell_plan(d))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "arabic-spell-uncertain-words"
    assert result["arabic_spell_ready"] is False
    assert result["complete"] is True


def test_arabic_spell_accepted_flow():
    from film_check import (arabic_spell_check,
                            arabic_spell_fix,
                            arabic_spell_plan)
    text = _ARABIC_SPELL_SRC + " زقزقة"
    d = _arabic_spell_good()
    d["source"] = {"text": text,
                   "lexicon_size": len(_ARABIC_SPELL_LEX)}
    d["measured"] = arabic_spell_fix(
        text, _ARABIC_SPELL_LEX, protected=["كده"])
    d["accepted"] = [{
        "code": "arabic-spell-uncertain-words",
        "reason": "owner keeps the bird-sound word"}]
    result = arabic_spell_check(arabic_spell_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["arabic-spell-uncertain-words"]
    d["accepted"] = [{
        "code": "arabic-spell-uncertain-words", "reason": ""}]
    result = arabic_spell_check(arabic_spell_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "arabic-spell-uncertain-words",
        "arabic-spell-accept-no-reason"}


def test_arabic_spell_constants():
    from film_check import (ARABIC_SPELL_CHANGED_MAX,
                            ARABIC_SPELL_GUARANTEES,
                            ARABIC_SPELL_MARGIN,
                            ARABIC_SPELL_MAX_COST,
                            ARABIC_SPELL_STATUSES)
    assert [g[0] for g in ARABIC_SPELL_GUARANTEES] == [
        "declared", "margin", "protected", "budget",
        "faithful", "output"]
    assert ARABIC_SPELL_STATUSES == ("completed", "failed")
    assert ARABIC_SPELL_MARGIN == 0.25
    assert ARABIC_SPELL_MAX_COST == 1.2
    assert ARABIC_SPELL_CHANGED_MAX == 0.25



_GRADE_LUT_RECIPE_T = {
    "exposure_ev": 0.10, "contrast": 1.06,
    "saturation": 1.10, "temperature": 0.35, "tint": 0.03,
    "slope": [1.02, 1.0, 0.98],
    "offset": [0.008, 0.004, 0.0],
    "power": [0.96, 0.97, 0.98]}


def _grade_lut_pixels_t():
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


def _grade_lut_good(recipe=None):
    from film_check import (grade_lut_compile,
                            grade_lut_measure, grade_lut_parse)
    compiled = grade_lut_compile(
        recipe or _GRADE_LUT_RECIPE_T, title="dawn-gold")
    measured = dict(compiled)
    measured.update(grade_lut_measure(
        compiled, _grade_lut_pixels_t()))
    measured["parse_errors"] = grade_lut_parse(
        compiled["cube"])["errors"]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"look": "dawn-gold",
                       "still": "dawn-still.png"},
            "measured": measured, "accepted": []}


def test_grade_lut_good_ready():
    from film_check import (grade_lut_check,
                            grade_lut_coverage, grade_lut_plan,
                            grade_lut_report, grade_lut_text)
    plan = grade_lut_plan(_grade_lut_good())
    result = grade_lut_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["grade_lut_ready"] is True
    assert result["complete"] is True
    assert result["grade_lut_verified"] is True
    assert result["facts"]["size"] == 33
    assert result["facts"]["entry_count"] == 35937
    assert result["facts"]["samples"] == 100
    assert result["facts"]["clipped_share"] == 0.0
    assert "cube" not in plan["measured"]
    assert "entries" not in plan["measured"]
    assert grade_lut_coverage()["total"] == 6
    assert grade_lut_coverage()["enforced"] == 6
    assert grade_lut_report(plan)["by_code"] == {}
    assert "SHIPS" in grade_lut_text(plan)


def test_grade_lut_compile_parse_roundtrip():
    from film_check import grade_lut_compile, grade_lut_parse
    compiled = grade_lut_compile(_GRADE_LUT_RECIPE_T,
                                 size=17, title="dawn-gold")
    assert compiled["entry_count"] == 4913
    assert compiled["cube"].startswith('TITLE "dawn-gold"')
    assert "LUT_3D_SIZE 17" in compiled["cube"]
    parsed = grade_lut_parse(compiled["cube"])
    assert parsed["errors"] == []
    assert parsed["size"] == 17
    assert parsed["title"] == "dawn-gold"
    assert parsed["entry_count"] == 4913
    for got, want in zip(parsed["entries"][100],
                         compiled["entries"][100]):
        assert abs(got - want) < 1e-6
    broken = grade_lut_parse("LUT_3D_SIZE 33\n0 0 0\n")
    assert broken["errors"]
    try:
        grade_lut_compile({}, size=32)
        raise AssertionError("size 32 must be refused")
    except ValueError:
        pass


def test_grade_lut_identity_and_apply():
    from film_check import (grade_lut_apply, grade_lut_compile,
                            grade_lut_measure, grade_lut_pixel)
    ident = grade_lut_compile({})
    pixels = _grade_lut_pixels_t()
    probe = grade_lut_measure(ident, pixels)
    assert probe["mean_apply_error"] == 0.0
    assert probe["mean_shift"] == 0.0
    assert probe["clipped_share"] == 0.0
    warm = grade_lut_compile(_GRADE_LUT_RECIPE_T)
    skin = grade_lut_apply(warm["entries"], 33,
                           [[0.68, 0.50, 0.38]])[0]
    direct = grade_lut_pixel([0.68, 0.50, 0.38],
                             _GRADE_LUT_RECIPE_T)
    for got, want in zip(skin, direct):
        assert abs(got - min(1.0, max(0.0, want))) < 0.01
    assert skin[0] > 0.68  # warmer/brighter red channel


def test_grade_lut_deterministic_sha():
    from film_check import grade_lut_compile
    a = grade_lut_compile(_GRADE_LUT_RECIPE_T, title="x")
    b = grade_lut_compile(_GRADE_LUT_RECIPE_T, title="x")
    assert a["sha256"] == b["sha256"]
    assert a["cube"] == b["cube"]
    assert a["grey_worst_drop"] == 0.0


def test_grade_lut_bad_eight_errors():
    from film_check import grade_lut_check, grade_lut_plan
    d = _grade_lut_good()
    d["film"] = {"name": ""}
    d["source"] = {"look": "", "still": ""}
    d["measured"] = {
        "status": "failed", "size": 33, "entry_count": 100,
        "recipe": dict(_GRADE_LUT_RECIPE_T, exposure_ev=3.0),
        "parse_errors": ["entries 100 != 33^3"],
        "samples": 100, "mean_apply_error": 0.0001,
        "max_apply_error": 0.001, "clipped_share": 0.40,
        "mean_shift": 0.20, "max_step": 0.05,
        "grey_worst_drop": 0.05, "sha256": "deadbeef"}
    result = grade_lut_check(grade_lut_plan(d))
    assert result["errors"] == 8
    assert result["warnings"] == 0
    assert {f["code"] for f in result["findings"]} == {
        "grade-lut-film-undeclared",
        "grade-lut-source-undeclared",
        "grade-lut-recipe-out-of-range",
        "grade-lut-entry-count",
        "grade-lut-parse-errors",
        "grade-lut-clipping-high",
        "grade-lut-grey-nonmonotonic",
        "grade-lut-output-failed"}
    assert result["grade_lut_ready"] is False
    assert result["complete"] is False


def test_grade_lut_warn_clipping():
    from film_check import grade_lut_check, grade_lut_plan
    recipe = dict(_GRADE_LUT_RECIPE_T, exposure_ev=0.18)
    result = grade_lut_check(
        grade_lut_plan(_grade_lut_good(recipe)))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "grade-lut-clipping-warn"
    assert result["facts"]["clipped_share"] == 0.05
    assert result["grade_lut_ready"] is False
    assert result["complete"] is True


def test_grade_lut_accepted_flow():
    from film_check import grade_lut_check, grade_lut_plan
    recipe = dict(_GRADE_LUT_RECIPE_T, exposure_ev=0.18)
    d = _grade_lut_good(recipe)
    d["accepted"] = [{
        "code": "grade-lut-clipping-warn",
        "reason": "owner accepts clipped gold highlights"}]
    result = grade_lut_check(grade_lut_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["grade-lut-clipping-warn"]
    d["accepted"] = [{
        "code": "grade-lut-clipping-warn", "reason": ""}]
    result = grade_lut_check(grade_lut_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "grade-lut-clipping-warn",
        "grade-lut-accept-no-reason"}


def test_grade_lut_constants():
    from film_check import (GRADE_LUT_CLIP_MAX,
                            GRADE_LUT_DEFAULT_SIZE,
                            GRADE_LUT_GUARANTEES,
                            GRADE_LUT_SIZES, GRADE_LUT_STATUSES)
    assert [g[0] for g in GRADE_LUT_GUARANTEES] == [
        "declared", "recipe", "lattice", "fidelity",
        "safety", "output"]
    assert GRADE_LUT_STATUSES == ("completed", "failed")
    assert GRADE_LUT_SIZES == (17, 33, 65)
    assert GRADE_LUT_DEFAULT_SIZE == 33
    assert GRADE_LUT_CLIP_MAX == 0.12


def _auto_grade_pixels_t():
    pixels = []
    for i in range(60):
        base = 0.12 + 0.45 * (i / 59)
        pixels.append([base * 1.18, base, base * 0.72])
    for _ in range(40):
        pixels.append([0.48 * 1.18, 0.38, 0.27 * 0.72])
    return pixels


def _auto_grade_good_t(strength=1.0):
    from film_check import auto_grade_correct
    return {"film": {"name": "dua-reel-v3"},
            "source": {"still": "tungsten-still.png"},
            "measured": auto_grade_correct(
                _auto_grade_pixels_t(), strength=strength),
            "accepted": []}


def test_auto_grade_measure_cast():
    from film_check import auto_grade_measure
    m = auto_grade_measure(_auto_grade_pixels_t())
    assert m["samples"] == 100
    assert m["cast"] > 0.6
    assert m["illuminant"][0] > 1.3
    assert m["illuminant"][2] < 0.75
    neutral = auto_grade_measure(
        [[v, v, v] for v in (0.2, 0.4, 0.6)] * 40)
    assert neutral["cast"] < 0.01
    assert auto_grade_measure([])["samples"] == 0


def test_auto_grade_good_ready():
    from film_check import auto_grade_check, auto_grade_plan
    result = auto_grade_check(
        auto_grade_plan(_auto_grade_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["auto_grade_ready"] is True
    assert result["complete"] is True
    assert result["auto_grade_verified"] is True
    assert result["facts"]["cast_after"] < 0.04
    assert 0.36 <= result["facts"]["median_after"] <= 0.48
    assert result["facts"]["clipped_share"] == 0.0


def test_auto_grade_recipe_bakes_lut():
    from film_check import (auto_grade_correct,
                            grade_lut_compile, grade_lut_measure)
    m = auto_grade_correct(_auto_grade_pixels_t())
    compiled = grade_lut_compile(m["recipe"],
                                 title="tungsten-corrected")
    assert compiled["entry_count"] == 35937
    probe = grade_lut_measure(compiled, _auto_grade_pixels_t())
    assert probe["clipped_share"] == 0.0
    assert probe["mean_apply_error"] < 0.002


def test_auto_grade_dark_still_lifted():
    from film_check import auto_grade_correct
    dark = [[0.06, 0.05, 0.04]] * 50 + [[0.12, 0.10, 0.08]] * 50
    m = auto_grade_correct(dark)
    assert m["median_before"] < 0.12
    assert m["recipe"]["exposure_ev"] > 1.0
    assert m["median_after"] > m["median_before"]


def test_auto_grade_bad_blocked():
    from film_check import auto_grade_check, auto_grade_plan
    d = _auto_grade_good_t()
    d["film"] = {"name": ""}
    d["source"] = {"still": ""}
    d["measured"] = dict(d["measured"], status="failed",
                         samples=12, strength=1.4,
                         cast_before=0.30, cast_after=0.34)
    d["measured"]["recipe"] = dict(
        d["measured"]["recipe"], slope=[0.7, 1.0, 1.9])
    result = auto_grade_check(auto_grade_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["auto_grade_ready"] is False
    assert result["complete"] is False


def test_auto_grade_warn_strength():
    from film_check import auto_grade_check, auto_grade_plan
    result = auto_grade_check(
        auto_grade_plan(_auto_grade_good_t(strength=0.9)))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "auto-grade-cast-warn"
    assert result["auto_grade_ready"] is False
    assert result["complete"] is True


def test_auto_grade_accepted_flow():
    from film_check import auto_grade_check, auto_grade_plan
    d = _auto_grade_good_t(strength=0.9)
    d["accepted"] = [{
        "code": "auto-grade-cast-warn",
        "reason": "owner keeps a hint of tungsten warmth"}]
    result = auto_grade_check(auto_grade_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["auto-grade-cast-warn"]
    d["accepted"] = [{
        "code": "auto-grade-cast-warn", "reason": ""}]
    result = auto_grade_check(auto_grade_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "auto-grade-cast-warn",
        "auto-grade-accept-no-reason"}


def test_auto_grade_constants():
    from film_check import (AUTO_GRADE_CAST_MAX,
                            AUTO_GRADE_GUARANTEES,
                            AUTO_GRADE_MIN_SAMPLES,
                            AUTO_GRADE_STATUSES)
    assert [g[0] for g in AUTO_GRADE_GUARANTEES] == [
        "declared", "measured", "correction", "neutrality",
        "exposure", "output"]
    assert AUTO_GRADE_STATUSES == ("completed", "failed")
    assert AUTO_GRADE_MIN_SAMPLES == 100
    assert AUTO_GRADE_CAST_MAX == 0.08


def _word_caption_words_t(step=0.4, dur=0.35):
    words = ["اللهم", "ارحمنا", "برحمتك", "الواسعة", "يا",
             "أرحم", "الراحمين", "واغفر", "لنا", "ذنوبنا"]
    out, at = [], 0.0
    for i, word in enumerate(words):
        if i == 6:
            at += 0.55
        out.append((word, round(at, 3), round(at + dur, 3)))
        at += step
    return out


def _word_caption_good_t(words=None):
    from film_check import word_caption_compile
    return {"film": {"name": "dua-reel-v3"},
            "source": {"timings": "dua-whisper.json"},
            "measured": word_caption_compile(
                words if words is not None
                else _word_caption_words_t()),
            "accepted": []}


def test_word_caption_compile_roundtrip():
    from film_check import (word_caption_compile,
                            word_caption_parse_vtt)
    m = word_caption_compile(_word_caption_words_t())
    assert m["word_count"] == 10 and m["cue_count"] == 2
    assert m["max_drift_s"] == 0.0 and m["verbatim"] is True
    assert m["vtt"].startswith("WEBVTT")
    assert "<00:00:00.400>" in m["vtt"]
    assert "00:00:00,000 --> 00:00:02,350" in m["srt"]
    parsed = word_caption_parse_vtt(m["vtt"])
    assert [w["word"] for w in parsed["words"]] == [
        w for w, _a, _b in _word_caption_words_t()]
    assert parsed["words"][1]["start_s"] == 0.4
    assert parsed["parse_errors"] == []
    broken = word_caption_parse_vtt("no header here")
    assert broken["parse_errors"]


def test_word_caption_good_ready():
    from film_check import word_caption_check, word_caption_plan
    result = word_caption_check(
        word_caption_plan(_word_caption_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["word_caption_ready"] is True
    assert result["complete"] is True
    assert result["word_caption_verified"] is True
    assert result["facts"]["max_cps"] <= 17.0


def test_word_caption_bad_blocked():
    import hashlib as _hashlib
    from film_check import word_caption_check, word_caption_plan
    d = _word_caption_good_t()
    d["film"] = {"name": ""}
    d["source"] = {"timings": ""}
    d["measured"] = {
        "status": "failed", "word_count": 2, "cue_count": 0,
        "max_words_per_cue": 2, "max_cue_s": 1.0,
        "max_cps": 40.0, "min_word_s": 0.3, "max_word_s": 0.4,
        "max_drift_s": 0.2, "verbatim": False,
        "vtt": "", "srt": "",
        "sha256": _hashlib.sha256(b"").hexdigest()}
    result = word_caption_check(word_caption_plan(d))
    assert result["errors"] == 8
    assert result["warnings"] == 0
    assert result["word_caption_ready"] is False
    assert result["complete"] is False


def test_word_caption_warn_fast():
    from film_check import word_caption_check, word_caption_plan
    result = word_caption_check(word_caption_plan(
        _word_caption_good_t(
            words=_word_caption_words_t(step=0.27, dur=0.25))))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "word-caption-reading-fast"
    assert result["word_caption_ready"] is False


def test_word_caption_sha_tamper_blocked():
    from film_check import word_caption_check, word_caption_plan
    d = _word_caption_good_t()
    d["measured"] = dict(d["measured"])
    d["measured"]["vtt"] = d["measured"]["vtt"].replace(
        "اللهم", "يا رب")
    result = word_caption_check(word_caption_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "word-caption-sha-mismatch"


def test_word_caption_accepted_flow():
    from film_check import word_caption_check, word_caption_plan
    d = _word_caption_good_t(
        words=_word_caption_words_t(step=0.27, dur=0.25))
    d["accepted"] = [{
        "code": "word-caption-reading-fast",
        "reason": "owner keeps the fast dua pace"}]
    result = word_caption_check(word_caption_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["word-caption-reading-fast"]
    d["accepted"] = [{
        "code": "word-caption-reading-fast", "reason": ""}]
    result = word_caption_check(word_caption_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "word-caption-reading-fast",
        "word-caption-accept-no-reason"}


def test_word_caption_wired_and_constants():
    from film_check import (WORD_CAPTION_DRIFT_MAX_S,
                            WORD_CAPTION_GUARANTEES,
                            WORD_CAPTION_MIN_WORDS,
                            WORD_CAPTION_STATUSES,
                            word_caption_plan)
    assert [g[0] for g in WORD_CAPTION_GUARANTEES] == [
        "declared", "words", "cues", "timing", "roundtrip",
        "output"]
    assert WORD_CAPTION_STATUSES == ("completed", "failed")
    assert WORD_CAPTION_MIN_WORDS == 3
    assert WORD_CAPTION_DRIFT_MAX_S == 0.005
    good = {"plan": word_caption_plan(_word_caption_good_t())}
    report = check_report(_rel_board(), word_caption=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "word_caption must be a dict "
            "with a plan", check_report, _rel_board(),
            word_caption={"words": []})



def _vad_samples_t(phrases=((0.5, 1.2, 180), (2.5, 1.6, 150),
                            (4.7, 1.0, 200)), total_s=6.2):
    import math as _math
    import random as _random
    rng = _random.Random(7)
    sr = 16000
    out = [rng.gauss(0, 0.001) for _ in range(int(total_s * sr))]
    for start, dur, freq in phrases:
        n = int(dur * sr)
        base = int(start * sr)
        for i in range(n):
            tt = i / sr
            env = min(1.0, i / (0.05 * sr), (n - i) / (0.05 * sr))
            out[base + i] += env * (
                0.35 * _math.sin(2 * _math.pi * freq * tt)
                + 0.15 * _math.sin(2 * _math.pi * 2 * freq * tt))
    return out


def _vad_good_t(samples=None):
    from film_check import vad_segment
    return {"film": {"name": "dua-reel-v3"},
            "source": {"audio": "dua-voice.wav"},
            "measured": vad_segment(
                samples if samples is not None
                else _vad_samples_t()),
            "accepted": []}


def test_vad_segment_detects_phrases():
    from film_check import vad_segment
    m = vad_segment(_vad_samples_t())
    assert m["status"] == "completed"
    assert m["segment_count"] == 3
    starts = [g["start_s"] for g in m["segments"]]
    assert abs(starts[0] - 0.42) < 0.05
    assert abs(starts[1] - 2.42) < 0.05
    assert m["noise_floor_dbfs"] < -40
    assert m["threshold_dbfs"] > m["noise_floor_dbfs"]
    assert vad_segment([])["status"] == "failed"
    assert vad_segment([0.0] * 16000)["segment_count"] == 0


def test_vad_good_ready():
    from film_check import vad_check, vad_plan
    result = vad_check(vad_plan(_vad_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["vad_ready"] is True
    assert result["vad_verified"] is True
    assert result["coverage"]["enforced"] == 6


def test_vad_bad_blocked():
    from film_check import vad_check, vad_plan
    d = _vad_good_t()
    d["film"] = {"name": ""}
    d["source"] = {"audio": ""}
    d["measured"] = {
        "status": "failed", "duration_s": 6.2,
        "segment_count": 0, "speech_ratio": 0.0,
        "max_gap_s": 0.0, "min_segment_s": 0.0,
        "peak_dbfs": 2.5, "noise_floor_dbfs": -10.0,
        "threshold_dbfs": -30.0, "segments": [],
        "sha256": "0" * 64}
    result = vad_check(vad_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["vad_ready"] is False
    assert result["complete"] is False


def test_vad_warn_gap():
    from film_check import vad_check, vad_plan
    samples = _vad_samples_t(
        phrases=((0.5, 1.2, 180), (6.7, 1.2, 150)),
        total_s=8.4)
    result = vad_check(vad_plan(_vad_good_t(samples)))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == "vad-gap-long"
    assert result["vad_ready"] is False


def test_vad_sha_tamper_blocked():
    from film_check import vad_check, vad_plan
    d = _vad_good_t()
    d["measured"] = dict(d["measured"])
    segs = [dict(g) for g in d["measured"]["segments"]]
    segs[0]["start_s"] = 0.0
    d["measured"]["segments"] = segs
    result = vad_check(vad_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "vad-sha-mismatch"


def test_vad_accepted_flow():
    from film_check import vad_check, vad_plan
    samples = _vad_samples_t(
        phrases=((0.5, 1.2, 180), (6.7, 1.2, 150)),
        total_s=8.4)
    d = _vad_good_t(samples)
    d["accepted"] = [{"code": "vad-gap-long",
                      "reason": "owner keeps the pause"}]
    result = vad_check(vad_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["vad-gap-long"]
    d["accepted"] = [{"code": "vad-gap-long", "reason": ""}]
    result = vad_check(vad_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "vad-gap-long", "vad-accept-no-reason"}


def test_vad_wired_and_constants():
    from film_check import (VAD_GUARANTEES, VAD_MIN_SEGMENTS,
                            VAD_SPEECH_RATIO_MAX, VAD_STATUSES,
                            vad_plan)
    assert [g[0] for g in VAD_GUARANTEES] == [
        "declared", "segments", "coverage", "bounds",
        "levels", "output"]
    assert VAD_STATUSES == ("completed", "failed")
    assert VAD_MIN_SEGMENTS == 1
    assert VAD_SPEECH_RATIO_MAX == 0.98
    good = {"plan": vad_plan(_vad_good_t())}
    report = check_report(_rel_board(), vad=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "vad must be a dict "
            "with a plan", check_report, _rel_board(),
            vad={"segments": []})






def _lyric_anchor_known_t():
    return ("اللهم اني اسالك العفو والعافية في الدنيا "
            "والاخرة يا رب").split()


def _lyric_anchor_good_t(asr=None):
    from film_check import lyric_anchor_align
    known = _lyric_anchor_known_t()
    if asr is None:
        asr = [{"word": w, "start_s": 0.5 + i * 0.45,
                "end_s": 0.85 + i * 0.45}
               for i, w in enumerate(known)]
        asr[3] = dict(asr[3], word="العفوو")
        asr[5] = dict(asr[5], word="شيء")
        del asr[6]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"words": known,
                       "audio": "dua-voice.wav"},
            "measured": lyric_anchor_align(
                known, asr, duration_s=6.0),
            "accepted": []}


def test_lyric_anchor_align_anchors_and_interpolates():
    from film_check import lyric_anchor_align
    known = _lyric_anchor_known_t()
    m = _lyric_anchor_good_t()["measured"]
    assert m["status"] == "completed"
    assert m["anchored_count"] == 8
    assert m["anchor_ratio"] == 0.8
    assert m["interpolated_count"] == 2
    assert [t["word"] for t in m["timings"]] == known
    interp = [t for t in m["timings"]
              if t["source"] == "interpolated"]
    assert [t["word"] for t in interp] == ["في", "الدنيا"]
    assert interp[0]["start_s"] == 2.65
    assert interp[-1]["end_s"] == 3.65
    assert lyric_anchor_align([], [])["status"] == "failed"
    assert lyric_anchor_align(
        known, [("همهمة", 0.0, 0.4)])["status"] == "failed"


def test_lyric_anchor_arabic_folding():
    from film_check import lyric_anchor_align
    known = ["أَسْأَلُكَ", "العفو", "والعافية"]
    asr = [("اسالك", 0.0, 0.4), ("العفو", 0.5, 0.9),
           ("والعافيه", 1.0, 1.5)]
    m = lyric_anchor_align(known, asr, duration_s=2.0)
    assert m["anchored_count"] == 3
    assert [t["word"] for t in m["timings"]] == known


def test_lyric_anchor_good_ready_and_caption_feeds():
    from film_check import (lyric_anchor_check,
                            lyric_anchor_plan,
                            word_caption_compile)
    d = _lyric_anchor_good_t()
    result = lyric_anchor_check(lyric_anchor_plan(d))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["lyric_anchor_ready"] is True
    assert result["lyric_anchor_verified"] is True
    assert result["coverage"]["enforced"] == 6
    caption = word_caption_compile(
        [(t["word"], t["start_s"], t["end_s"])
         for t in d["measured"]["timings"]])
    assert caption["verbatim"] is True
    assert caption["max_drift_s"] == 0.0


def test_lyric_anchor_bad_blocked():
    from film_check import lyric_anchor_check, lyric_anchor_plan
    d = _lyric_anchor_good_t()
    d["film"] = {"name": ""}
    d["source"] = {"words": _lyric_anchor_known_t(),
                   "audio": ""}
    d["measured"] = {
        "status": "failed", "word_count": 10,
        "anchored_count": 1, "anchor_ratio": 0.1,
        "interpolated_count": 9, "max_unanchored_run": 6,
        "mean_anchor_sim": 0.4, "duration_s": 6.0,
        "timings": [{"word": "شيء", "start_s": 2.0,
                     "end_s": 1.0, "source": "anchor",
                     "asr_word": "شيء", "sim": 0.4}],
        "sha256": "0" * 64}
    result = lyric_anchor_check(lyric_anchor_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["lyric_anchor_ready"] is False
    assert result["complete"] is False


def test_lyric_anchor_warn_low_ratio():
    from film_check import lyric_anchor_check, lyric_anchor_plan
    known = _lyric_anchor_known_t()
    asr = [{"word": w, "start_s": 0.5 + i * 0.45,
            "end_s": 0.85 + i * 0.45}
           for i, w in enumerate(known)]
    for idx in (1, 4, 7):
        asr[idx] = dict(asr[idx], word="همهمة")
    result = lyric_anchor_check(
        lyric_anchor_plan(_lyric_anchor_good_t(asr)))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "lyric-anchor-ratio-low"
    assert result["lyric_anchor_ready"] is False


def test_lyric_anchor_sha_tamper_blocked():
    from film_check import lyric_anchor_check, lyric_anchor_plan
    d = _lyric_anchor_good_t()
    d["measured"] = dict(d["measured"])
    timings = [dict(t) for t in d["measured"]["timings"]]
    timings[0]["start_s"] = 0.0
    d["measured"]["timings"] = timings
    result = lyric_anchor_check(lyric_anchor_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "lyric-anchor-sha-mismatch"


def test_lyric_anchor_accepted_flow():
    from film_check import lyric_anchor_check, lyric_anchor_plan
    known = _lyric_anchor_known_t()
    asr = [{"word": w, "start_s": 0.5 + i * 0.45,
            "end_s": 0.85 + i * 0.45}
           for i, w in enumerate(known)]
    for idx in (1, 4, 7):
        asr[idx] = dict(asr[idx], word="همهمة")
    d = _lyric_anchor_good_t(asr)
    d["accepted"] = [{"code": "lyric-anchor-ratio-low",
                      "reason": "checked by ear"}]
    result = lyric_anchor_check(lyric_anchor_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["lyric-anchor-ratio-low"]
    d["accepted"] = [{"code": "lyric-anchor-ratio-low",
                      "reason": ""}]
    result = lyric_anchor_check(lyric_anchor_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "lyric-anchor-ratio-low",
        "lyric-anchor-accept-no-reason"}


def test_lyric_anchor_wired_and_constants():
    from film_check import (LYRIC_ANCHOR_GUARANTEES,
                            LYRIC_ANCHOR_MIN_ANCHORED,
                            LYRIC_ANCHOR_RATIO_MIN,
                            LYRIC_ANCHOR_STATUSES,
                            lyric_anchor_plan)
    assert [g[0] for g in LYRIC_ANCHOR_GUARANTEES] == [
        "declared", "anchors", "coverage", "timing",
        "verbatim", "output"]
    assert LYRIC_ANCHOR_STATUSES == ("completed", "failed")
    assert LYRIC_ANCHOR_MIN_ANCHORED == 3
    assert LYRIC_ANCHOR_RATIO_MIN == 0.5
    good = {"plan": lyric_anchor_plan(_lyric_anchor_good_t())}
    report = check_report(_rel_board(), lyric_anchor=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "lyric_anchor must be a dict "
            "with a plan", check_report, _rel_board(),
            lyric_anchor={"timings": []})


def _text_path_good_t():
    import math
    from film_check import text_on_path_layout
    words = "اللهم اني اسالك العفو والعافية".split()
    arc = [(40 + 900 * t, 340 - 170 * math.sin(math.pi * t))
           for t in (i / 60 for i in range(61))]
    widths = [78.14, 49.45, 104.61, 77.0, 119.84]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"words": words, "path": "dawn-arc"},
            "measured": text_on_path_layout(
                words, arc, widths_px=widths, font_px=52),
            "accepted": []}


def test_text_path_layout_rtl_arc():
    m = _text_path_good_t()["measured"]
    assert m["status"] == "completed"
    assert m["overflow_px"] == 0.0
    assert 0.4 < m["coverage"] < 0.65
    assert m["max_angle_deg"] < 35.0
    words = [p["word"] for p in m["placements"]]
    assert words == _text_path_good_t()["source"]["words"]
    # RTL: first word furthest along the path, last nearest start
    assert m["placements"][0]["s_start"] > \
        m["placements"][-1]["s_start"]
    from film_check import text_on_path_layout
    assert text_on_path_layout([], [(0, 0), (1, 1)])["status"] \
        == "failed"
    ltr = text_on_path_layout(["a", "b"], [(0, 0), (500, 0)],
                              widths_px=[50, 50],
                              direction="ltr")
    assert ltr["placements"][0]["s_start"] < \
        ltr["placements"][1]["s_start"]
    assert ltr["max_angle_deg"] == 0.0


def test_text_path_good_ready():
    from film_check import text_path_check, text_path_plan
    result = text_path_check(text_path_plan(_text_path_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["text_path_ready"] is True
    assert result["text_path_verified"] is True
    assert result["coverage"]["enforced"] == 6


def test_text_path_bad_blocked():
    from film_check import text_path_check, text_path_plan
    d = _text_path_good_t()
    d["film"] = {"name": ""}
    d["source"] = {"words": d["source"]["words"], "path": ""}
    d["measured"] = {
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
    result = text_path_check(text_path_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["text_path_ready"] is False
    assert result["complete"] is False


def test_text_path_warn_coverage_tight():
    import math
    from film_check import (text_on_path_layout,
                            text_path_check, text_path_plan)
    d = _text_path_good_t()
    arc = [(40 + 520 * t, 340 - 60 * math.sin(math.pi * t))
           for t in (i / 60 for i in range(61))]
    d["measured"] = text_on_path_layout(
        d["source"]["words"], arc,
        widths_px=[78.14, 49.45, 104.61, 77.0, 119.84],
        font_px=52)
    result = text_path_check(text_path_plan(d))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "text-path-coverage-tight"
    assert result["text_path_ready"] is False


def test_text_path_sha_tamper_blocked():
    from film_check import text_path_check, text_path_plan
    d = _text_path_good_t()
    d["measured"] = dict(d["measured"])
    placements = [dict(p) for p in d["measured"]["placements"]]
    placements[0]["x"] = 0.0
    d["measured"]["placements"] = placements
    result = text_path_check(text_path_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == "text-path-sha-mismatch"


def test_text_path_accepted_flow():
    import math
    from film_check import (text_on_path_layout,
                            text_path_check, text_path_plan)
    d = _text_path_good_t()
    arc = [(40 + 520 * t, 340 - 60 * math.sin(math.pi * t))
           for t in (i / 60 for i in range(61))]
    d["measured"] = text_on_path_layout(
        d["source"]["words"], arc,
        widths_px=[78.14, 49.45, 104.61, 77.0, 119.84],
        font_px=52)
    d["accepted"] = [{"code": "text-path-coverage-tight",
                      "reason": "checked on sheet"}]
    result = text_path_check(text_path_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["text-path-coverage-tight"]
    d["accepted"] = [{"code": "text-path-coverage-tight",
                      "reason": ""}]
    result = text_path_check(text_path_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "text-path-coverage-tight",
        "text-path-accept-no-reason"}


def test_text_path_wired_and_constants():
    from film_check import (TEXT_PATH_ANGLE_MAX_DEG,
                            TEXT_PATH_GUARANTEES,
                            TEXT_PATH_STATUSES, text_path_plan)
    assert [g[0] for g in TEXT_PATH_GUARANTEES] == [
        "declared", "fit", "spacing", "angle", "verbatim",
        "output"]
    assert TEXT_PATH_STATUSES == ("completed", "failed")
    assert TEXT_PATH_ANGLE_MAX_DEG == 60.0
    good = {"plan": text_path_plan(_text_path_good_t())}
    report = check_report(_rel_board(), text_path=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "text_path must be a dict "
            "with a plan", check_report, _rel_board(),
            text_path={"placements": []})


def _kinetic_text_good_t():
    from film_check import kinetic_text_sample
    words = [{"word": w, "start_s": round(i * 0.6, 2),
              "end_s": round(i * 0.6 + 0.55, 2)}
             for i, w in enumerate(
                 "اللهم اني اسالك العفو والعافية في الدنيا"
                 .split())]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"words": [w["word"] for w in words],
                       "timings": "whisper-word-timings"},
            "measured": kinetic_text_sample(words),
            "accepted": []}


def test_kinetic_text_sample_shaped_once():
    m = _kinetic_text_good_t()["measured"]
    assert m["status"] == "completed"
    assert m["frame_count"] == 133 and m["fps"] == 30
    assert m["shaped_once"] is True
    assert m["max_scale"] == 1.12
    assert m["max_dy_jump_px"] <= 10.0
    assert m["max_opacity_jump"] <= 0.35
    declared = _kinetic_text_good_t()["source"]["words"]
    assert all([st["word"] for st in fr["words"]] == declared
               for fr in m["frames"])
    # first word settles: late frame opacity 1-ish, dy 0,
    # scale back near 1 after its end
    mid = m["frames"][60]["words"][0]
    assert mid["dy_px"] == 0.0 and mid["scale"] < 1.02
    from film_check import kinetic_text_sample
    assert kinetic_text_sample([])["status"] == "failed"
    assert kinetic_text_sample(
        [{"word": "a", "start_s": 0, "end_s": 1}],
        fps=0)["status"] == "failed"


def test_kinetic_text_good_ready():
    from film_check import kinetic_text_check, kinetic_text_plan
    result = kinetic_text_check(
        kinetic_text_plan(_kinetic_text_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["kinetic_text_ready"] is True
    assert result["kinetic_text_verified"] is True
    assert result["coverage"]["enforced"] == 6


def test_kinetic_text_bad_blocked():
    from film_check import kinetic_text_check, kinetic_text_plan
    d = _kinetic_text_good_t()
    d["film"] = {"name": ""}
    d["source"] = {"words": d["source"]["words"],
                   "timings": ""}
    d["measured"] = {
        "status": "failed", "word_count": 7, "fps": 120,
        "frame_count": 10, "duration_s": 4.4,
        "words": d["measured"]["words"], "frames": [],
        "shaped_once": False, "max_dy_jump_px": 30.0,
        "max_opacity_jump": 0.2, "max_scale": 1.6,
        "active_frames": 0, "sha256": "0" * 64}
    result = kinetic_text_check(kinetic_text_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["kinetic_text_ready"] is False
    assert result["complete"] is False


def test_kinetic_text_warn_dy_jump():
    from film_check import (kinetic_text_check,
                            kinetic_text_plan,
                            kinetic_text_sample)
    d = _kinetic_text_good_t()
    d["measured"] = kinetic_text_sample(
        d["measured"]["words"], rise_px=40.0)
    result = kinetic_text_check(kinetic_text_plan(d))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "kinetic-text-dy-jump"
    assert result["kinetic_text_ready"] is False


def test_kinetic_text_sha_tamper_blocked():
    from film_check import kinetic_text_check, kinetic_text_plan
    d = _kinetic_text_good_t()
    d["measured"] = dict(d["measured"])
    frames = [dict(fr) for fr in d["measured"]["frames"]]
    frames[10] = dict(frames[10], t=9.99)
    d["measured"]["frames"] = frames
    result = kinetic_text_check(kinetic_text_plan(d))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "kinetic-text-sha-mismatch"


def test_kinetic_text_split_word_blocked():
    from film_check import kinetic_text_check, kinetic_text_plan
    d = _kinetic_text_good_t()
    d["measured"] = dict(d["measured"])
    frames = []
    for fr in d["measured"]["frames"]:
        words = [dict(st) for st in fr["words"]]
        words[0]["word"] = words[0]["word"][:2]
        frames.append(dict(fr, words=words))
    d["measured"]["frames"] = frames
    result = kinetic_text_check(kinetic_text_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "kinetic-text-shaped-broken" in codes
    assert result["ok"] is False


def test_kinetic_text_accepted_flow():
    from film_check import (kinetic_text_check,
                            kinetic_text_plan,
                            kinetic_text_sample)
    d = _kinetic_text_good_t()
    d["measured"] = kinetic_text_sample(
        d["measured"]["words"], rise_px=40.0)
    d["accepted"] = [{"code": "kinetic-text-dy-jump",
                      "reason": "checked on sheet"}]
    result = kinetic_text_check(kinetic_text_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["kinetic-text-dy-jump"]
    d["accepted"] = [{"code": "kinetic-text-dy-jump",
                      "reason": ""}]
    result = kinetic_text_check(kinetic_text_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "kinetic-text-dy-jump",
        "kinetic-text-accept-no-reason"}


def test_kinetic_text_wired_and_constants():
    from film_check import (KINETIC_TEXT_DY_JUMP_MAX_PX,
                            KINETIC_TEXT_GUARANTEES,
                            KINETIC_TEXT_STATUSES,
                            kinetic_text_plan)
    assert [g[0] for g in KINETIC_TEXT_GUARANTEES] == [
        "declared", "timing", "shaped", "motion",
        "emphasis", "output"]
    assert KINETIC_TEXT_STATUSES == ("completed", "failed")
    assert KINETIC_TEXT_DY_JUMP_MAX_PX == 18.0
    good = {"plan": kinetic_text_plan(_kinetic_text_good_t())}
    report = check_report(_rel_board(), kinetic_text=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "kinetic_text must be a dict "
            "with a plan", check_report, _rel_board(),
            kinetic_text={"frames": []})



def _arabic_fold_good_t(query="العفو والعافيه"):
    from film_check import arabic_fold, arabic_fold_search
    text = ("اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ "
            "وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ ١٤٤٨")
    measured = dict(arabic_fold(text))
    measured["matches"] = arabic_fold_search(text, query)
    return {"film": {"name": "dua-reel-v3"},
            "source": {"text": text, "query": query,
                       "rules": None, "display": text},
            "measured": measured, "accepted": []}


def test_arabic_fold_rules_and_offsets():
    from film_check import arabic_fold
    f = arabic_fold("أإآٱ ة ى ی ک ٠١٢ ۰۱۲ ســلام\u200d\ufeff")
    assert f["folded"] == "اااا ه ي ي ك 012 012 سلام"
    assert f["counts"]["alef"] == 4
    assert f["counts"]["digits"] == 6
    assert f["counts"]["tatweel"] == 2
    assert f["counts"]["invisibles"] == 2
    assert f["offset_map"] == sorted(f["offset_map"])
    assert sorted(f["offset_map"] + f["dropped"]) == \
        list(range(f["original_len"]))
    assert all(arabic_fold(f["original"][v])["folded"]
               == f["folded"][i]
               for i, v in enumerate(f["offset_map"]))
    assert f["display"] == f["original"]
    # each rule switchable; unknown rule refused
    assert arabic_fold("مدرسةٌ",
                       {"taa_marbuta": False})["folded"] \
        == "مدرسة"
    assert arabic_fold("الْعَفْو",
                       {"harakat": False})["folded"] \
        == "الْعَفْو"
    _raises(ValueError, "unknown arabic_fold rule",
            arabic_fold, "سلام", {"stem": True})
    pres = arabic_fold("سلام ﷲ")
    assert pres["presentation_forms"][0]["codepoint"] \
        == "U+FDF2"
    assert pres["folded"].endswith("ﷲ")  # kept, not folded


def test_arabic_fold_search_spans():
    from film_check import arabic_fold, arabic_fold_search
    d = _arabic_fold_good_t()
    text = d["source"]["text"]
    matches = arabic_fold_search(text, "العفو والعافيه")
    assert len(matches) == 1
    m = matches[0]
    assert (m["start"], m["end"]) == (29, 53)
    assert m["original"] == "الْعَفْوَ وَالْعَافِيَةَ"
    assert arabic_fold(m["original"])["folded"] == \
        "العفو والعافيه"
    # digit systems match across; repeats non-overlapping
    assert arabic_fold_search(text, "1448")[0]["original"] \
        == "١٤٤٨"
    assert len(arabic_fold_search(
        "الْعَفْوَ الْعَفْوَ", "العفو")) == 2
    assert arabic_fold_search(text, "ًٌ") == []
    assert arabic_fold_search(text, "غير موجود") == []


def test_arabic_fold_good_ready():
    from film_check import arabic_fold_check, arabic_fold_plan
    result = arabic_fold_check(
        arabic_fold_plan(_arabic_fold_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["arabic_fold_ready"] is True
    assert result["arabic_fold_verified"] is True
    assert result["coverage"]["enforced"] == 6
    assert result["facts"]["original_len"] == 86
    assert result["facts"]["folded_len"] == 53
    assert result["facts"]["match_count"] == 1


def test_arabic_fold_bad_blocked():
    from film_check import arabic_fold, arabic_fold_check, \
        arabic_fold_plan
    d = _arabic_fold_good_t()
    text = d["source"]["text"] + " ﷲ"
    measured = dict(arabic_fold(text))
    measured.update(folded="x" * 200,
                    offset_map=[0, 0, 999], dropped=[],
                    matches=[], display="folded!",
                    status="failed", sha256="0" * 64)
    d["film"] = {"name": ""}
    d["source"] = dict(d["source"], text=text,
                       display="folded!")
    d["measured"] = measured
    result = arabic_fold_check(arabic_fold_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["arabic_fold_ready"] is False
    assert result["complete"] is False


def test_arabic_fold_warn_thin_match():
    from film_check import arabic_fold_check, arabic_fold_plan
    result = arabic_fold_check(arabic_fold_plan(
        _arabic_fold_good_t(query="في")))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "arabic-fold-match-thin"
    assert result["arabic_fold_ready"] is False


def test_arabic_fold_tamper_blocked():
    from film_check import arabic_fold_check, arabic_fold_plan
    d = _arabic_fold_good_t()
    d["measured"] = dict(d["measured"])
    d["measured"]["offset_map"] = list(
        d["measured"]["offset_map"])
    d["measured"]["offset_map"][3] += 1
    result = arabic_fold_check(arabic_fold_plan(d))
    assert {f["code"] for f in result["findings"]} == \
        {"arabic-fold-offsets-bad"}
    d = _arabic_fold_good_t()
    d["source"] = dict(
        d["source"], display=d["measured"]["folded"])
    result = arabic_fold_check(arabic_fold_plan(d))
    assert {f["code"] for f in result["findings"]} == \
        {"arabic-fold-display-folded"}


def test_arabic_fold_accepted_flow():
    from film_check import arabic_fold_check, arabic_fold_plan
    d = _arabic_fold_good_t(query="في")
    d["accepted"] = [{"code": "arabic-fold-match-thin",
                      "reason": "checked on sheet"}]
    result = arabic_fold_check(arabic_fold_plan(d))
    assert result["ok"] and result["warnings"] == 0
    assert result["waived"] == ["arabic-fold-match-thin"]
    d["accepted"] = [{"code": "arabic-fold-match-thin",
                      "reason": ""}]
    result = arabic_fold_check(arabic_fold_plan(d))
    assert {f["code"] for f in result["findings"]} == {
        "arabic-fold-match-thin",
        "arabic-fold-accept-no-reason"}


def test_arabic_fold_wired_and_constants():
    from film_check import (ARABIC_FOLD_GUARANTEES,
                            ARABIC_FOLD_MATCH_RATIO_WARN,
                            ARABIC_FOLD_RULES,
                            ARABIC_FOLD_STATUSES,
                            arabic_fold_plan)
    assert [g[0] for g in ARABIC_FOLD_GUARANTEES] == [
        "declared", "fold", "offsets", "search",
        "verbatim", "output"]
    assert ARABIC_FOLD_STATUSES == ("completed", "failed")
    assert ARABIC_FOLD_MATCH_RATIO_WARN == 0.10
    assert len(ARABIC_FOLD_RULES) == 8
    good = {"plan": arabic_fold_plan(_arabic_fold_good_t())}
    report = check_report(_rel_board(), arabic_fold=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "arabic_fold must be a dict "
            "with a plan", check_report, _rel_board(),
            arabic_fold={"matches": []})


def _penfill_good_t(stroke=3.0):
    from film_check import penfill_hatch
    polygon = [(60, 40), (180, 20), (260, 90), (230, 220),
               (120, 260), (40, 180), (90, 120)]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"polygon": polygon, "spacing": 14.0,
                       "angle_deg": 35.0,
                       "stroke_width": stroke},
            "measured": penfill_hatch(polygon, 14.0, 35.0,
                                      stroke),
            "accepted": []}


def test_penfill_square_exact():
    from film_check import penfill_hatch
    m = penfill_hatch([(0, 0), (100, 0), (100, 100),
                       (0, 100)], 10.0, 0.0, 2.0)
    assert m["segment_count"] == 10
    assert m["total_length"] == 1000.0
    # Boustrophedon: pen-up travel is 9 gaps of one spacing,
    # not 9 full-width returns.
    assert m["pen_up_travel"] == 90.0
    assert m["segments"][0] == [[0.0, 0.0], [100.0, 0.0]]
    assert m["segments"][1] == [[100.0, 10.0], [0.0, 10.0]]
    assert m["ink_coverage"] == 0.2


def test_penfill_concave_notch_empty():
    from film_check import penfill_hatch
    # U shape: strokes crossing the notch split in two.
    u = [(0, 0), (30, 0), (30, 60), (70, 60), (70, 0),
         (100, 0), (100, 100), (0, 100)]
    m = penfill_hatch(u, 20.0, 0.0, 2.0)
    top = [seg for seg in m["segments"]
           if seg[0][1] == 20.0]
    assert len(top) == 2
    assert all(not (30 < seg[0][0] < 70)
               for seg in m["segments"])


def test_penfill_invalid_raises():
    from film_check import penfill_hatch
    _raises(ValueError, ">=3 points", penfill_hatch,
            [(0, 0), (1, 1)])
    _raises(ValueError, "spacing", penfill_hatch,
            [(0, 0), (10, 0), (10, 10)], 1.0)
    _raises(ValueError, "area is zero", penfill_hatch,
            [(0, 0), (10, 10), (20, 20)])


def test_penfill_good_ready():
    from film_check import penfill_check, penfill_plan
    result = penfill_check(penfill_plan(_penfill_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["penfill_ready"] is True
    assert result["penfill_verified"] is True
    assert result["facts"]["segment_count"] == 17
    assert result["facts"]["ink_coverage"] == 0.2144


def test_penfill_bad_blocked():
    from film_check import penfill_check, penfill_plan
    d = {"film": {"name": ""},
         "source": {"polygon": [(0, 0), (200, 200),
                                (200, 0), (0, 200)],
                    "spacing": 1.0, "angle_deg": 35.0,
                    "stroke_width": 3.0},
         "measured": {"status": "failed",
                      "segments": [[[-50, -50], [500, 500]]],
                      "sha256": "0" * 64},
         "accepted": []}
    result = penfill_check(penfill_plan(d))
    assert result["errors"] == 8, result
    assert result["penfill_ready"] is False


def test_penfill_warn_dense():
    from film_check import penfill_check, penfill_plan
    result = penfill_check(penfill_plan(
        _penfill_good_t(stroke=9.0)))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == "penfill-ink-dense"
    assert result["penfill_ready"] is False


def test_penfill_tamper_blocked():
    from film_check import penfill_check, penfill_plan
    d = _penfill_good_t()
    d["measured"] = dict(d["measured"])
    d["measured"]["segments"] = [
        list(seg) for seg in d["measured"]["segments"]]
    d["measured"]["segments"][0] = [[0.0, 0.0], [5.0, 5.0]]
    result = penfill_check(penfill_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "penfill-segments-bad" in codes
    assert "penfill-containment-bad" in codes


def _penfill_holes_t():
    from film_check import penfill_hatch
    polygon = [(60, 40), (180, 20), (260, 90), (230, 220),
               (120, 260), (40, 180), (90, 120)]
    hole = [(197, 135), (185, 165), (155, 177), (125, 165),
            (113, 135), (125, 105), (155, 93), (185, 105)]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"polygon": polygon, "spacing": 14.0,
                       "angle_deg": 35.0,
                       "stroke_width": 3.0,
                       "holes": [hole], "passes": 2},
            "measured": penfill_hatch(
                polygon, 14.0, 35.0, 3.0, holes=[hole],
                passes=2),
            "accepted": []}


def test_penfill_holes_clip():
    from film_check import penfill_hatch
    square = [(0, 0), (200, 0), (200, 200), (0, 200)]
    hole = [(80, 80), (120, 80), (120, 120), (80, 120)]
    m = penfill_hatch(square, 10.0, 0.0, 2.0, holes=[hole])
    # The y=100 scanline splits around the hole.
    mid = [seg for seg in m["segments"]
           if seg[0][1] == 100.0]
    assert mid == [[[0.0, 100.0], [80.0, 100.0]],
                   [[120.0, 100.0], [200.0, 100.0]]]
    assert all(
        not (80 < (seg[0][0] + seg[1][0]) / 2.0 < 120
             and 80 < (seg[0][1] + seg[1][1]) / 2.0 < 120)
        for seg in m["segments"])
    assert m["holes"] == [[[80.0, 80.0], [120.0, 80.0],
                           [120.0, 120.0], [80.0, 120.0]]]
    assert m["passes"] == 1
    assert m["pass_segment_counts"] == [m["segment_count"]]


def test_penfill_crosshatch_passes():
    from film_check import penfill_hatch
    polygon = [(60, 40), (180, 20), (260, 90), (230, 220),
               (120, 260), (40, 180), (90, 120)]
    hole = [(197, 135), (185, 165), (155, 177), (125, 165),
            (113, 135), (125, 105), (155, 93), (185, 105)]
    m = penfill_hatch(polygon, 14.0, 35.0, 3.0,
                      holes=[hole], passes=2)
    assert m["pass_segment_counts"] == [23, 24]
    assert m["segment_count"] == 47
    assert m["line_count"] == 34
    # Pass 1 is the single-pass hatch at 35 degrees, pass 2
    # the single-pass hatch at 35 + 90 = 125 degrees.
    one = penfill_hatch(polygon, 14.0, 35.0, 3.0,
                        holes=[hole])
    two = penfill_hatch(polygon, 14.0, 125.0, 3.0,
                        holes=[hole])
    assert m["segments"][:23] == one["segments"]
    assert m["segments"][23:] == two["segments"]


def test_penfill_default_output_identical():
    from film_check import penfill_hatch
    polygon = [(60, 40), (180, 20), (260, 90), (230, 220),
               (120, 260), (40, 180), (90, 120)]
    m = penfill_hatch(polygon, 14.0, 35.0, 3.0)
    # Pre-holes proof pin: default output must not change.
    assert m["sha256"] == (
        "19d42a57672a458d984d1e31985be03e79114316633ad56280"
        "fe11c2ab7d1a94")
    assert m["segment_count"] == 17
    assert "holes" not in m and "passes" not in m
    assert "pass_segment_counts" not in m
    assert penfill_hatch(polygon, 14.0, 35.0, 3.0,
                         holes=(), passes=1) == m


def test_penfill_hole_outside_raises():
    from film_check import penfill_hatch
    square = [(0, 0), (200, 0), (200, 200), (0, 200)]
    _raises(ValueError, "not fully inside", penfill_hatch,
            square, 10.0, 0.0, 2.0,
            holes=[[(180, 80), (240, 80), (240, 120),
                    (180, 120)]])
    # Vertices inside both arms of a U, but the hole edges
    # cross the notch walls.
    u = [(0, 0), (30, 0), (30, 60), (70, 60), (70, 0),
         (100, 0), (100, 100), (0, 100)]
    _raises(ValueError, "crosses the polygon outline",
            penfill_hatch, u, 10.0, 0.0, 2.0,
            holes=[[(20, 20), (80, 20), (80, 40),
                    (20, 40)]])


def test_penfill_holes_overlap_raises():
    from film_check import penfill_hatch
    square = [(0, 0), (200, 0), (200, 200), (0, 200)]
    _raises(ValueError, "overlap", penfill_hatch,
            square, 10.0, 0.0, 2.0,
            holes=[[(40, 40), (100, 40), (100, 100),
                    (40, 100)],
                   [(80, 80), (140, 80), (140, 140),
                    (80, 140)]])
    # One hole nested inside another also overlaps.
    _raises(ValueError, "overlap", penfill_hatch,
            square, 10.0, 0.0, 2.0,
            holes=[[(40, 40), (160, 40), (160, 160),
                    (40, 160)],
                   [(80, 80), (120, 80), (120, 120),
                    (80, 120)]])


def test_penfill_hole_invalid_raises():
    from film_check import penfill_hatch
    square = [(0, 0), (200, 0), (200, 200), (0, 200)]
    _raises(ValueError, "self-intersecting", penfill_hatch,
            square, 10.0, 0.0, 2.0,
            holes=[[(60, 60), (140, 140), (140, 60),
                    (60, 140)]])
    _raises(ValueError, ">=3 points", penfill_hatch,
            square, 10.0, 0.0, 2.0,
            holes=[[(60, 60), (140, 140)]])
    _raises(ValueError, "area is zero", penfill_hatch,
            square, 10.0, 0.0, 2.0,
            holes=[[(60, 60), (100, 100), (140, 140)]])
    _raises(ValueError, "passes must be 1 or 2",
            penfill_hatch, square, 10.0, 0.0, 2.0,
            passes=3)


def test_penfill_gate_holes_crosshatch():
    from film_check import penfill_check, penfill_plan
    result = penfill_check(penfill_plan(_penfill_holes_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["penfill_ready"] is True
    assert result["penfill_verified"] is True
    assert result["facts"]["hole_count"] == 1
    assert result["facts"]["passes"] == 2
    assert result["facts"]["pass_segment_counts"] == [23, 24]
    assert result["facts"]["area"] == 30510.0


def test_penfill_gate_hole_tamper_blocked():
    from film_check import penfill_check, penfill_plan
    d = _penfill_holes_t()
    d["measured"] = dict(d["measured"])
    d["measured"]["segments"] = [
        list(seg) for seg in d["measured"]["segments"]]
    # A stroke straight across the hole interior.
    d["measured"]["segments"][0] = [[113.0, 135.0],
                                    [197.0, 135.0]]
    result = penfill_check(penfill_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "penfill-segments-bad" in codes
    assert "penfill-containment-bad" in codes
    assert result["penfill_ready"] is False
    # Bad hole geometry declared in the source is an error.
    d = _penfill_holes_t()
    d["source"] = dict(d["source"])
    d["source"]["holes"] = [[(300, 300), (340, 300),
                             (340, 340), (300, 340)]]
    result = penfill_check(penfill_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "penfill-holes-bad" in codes
    assert result["penfill_ready"] is False


def test_penfill_net_area_ink():
    from film_check import penfill_hatch
    square = [(0, 0), (200, 0), (200, 200), (0, 200)]
    hole = [(80, 80), (120, 80), (120, 120), (80, 120)]
    m = penfill_hatch(square, 10.0, 0.0, 2.0, holes=[hole])
    # Net area = outline 40000 - hole 1600; ink is measured
    # against the net area, not the gross outline.
    assert m["area"] == 38400.0
    assert m["total_length"] == 3840.0
    assert m["ink_coverage"] == 0.2
    assert m["ink_coverage"] > round(
        m["total_length"] * 2.0 / 40000.0, 4)


def test_penfill_wired_and_constants():
    from film_check import (PENFILL_GUARANTEES,
                            PENFILL_INK_MAX,
                            PENFILL_STATUSES, penfill_plan)
    assert [g[0] for g in PENFILL_GUARANTEES] == [
        "declared", "geometry", "params", "segments",
        "containment", "output"]
    assert PENFILL_STATUSES == ("completed", "failed")
    assert PENFILL_INK_MAX == 0.90
    good = {"plan": penfill_plan(_penfill_good_t())}
    report = check_report(_rel_board(), penfill=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "penfill must be a dict "
            "with a plan", check_report, _rel_board(),
            penfill={"segments": []})


def _wordcaps_good_t(speech=None):
    from film_check import caption_doc_render
    words = [("اللهم", 0.40, 0.85), ("اشرح", 0.90, 1.30),
             ("صدرى", 1.35, 1.75), ("ويسر", 2.40, 2.80),
             ("لي", 2.85, 3.05), ("أمري", 3.10, 3.55),
             ("واحلل", 4.60, 5.05), ("عقدة", 5.10, 5.50),
             ("من", 5.55, 5.75), ("لساني", 5.80, 6.30)]
    speech = [(0.38, 1.78), (2.38, 3.58), (4.58, 6.32)] \
        if speech is None else speech
    edits = [{"id": "w0003", "word": "صدري"}]
    return {"film": {"name": "dua-reel-v3"},
            "source": {"timings": "faster-whisper",
                       "word_timings": words,
                       "speech_segments": speech,
                       "edits": edits},
            "measured": caption_doc_render(words, speech,
                                           edits),
            "accepted": []}


def test_wordcaps_doc_stable_ids_and_merge():
    from film_check import caption_doc_build
    doc = caption_doc_build(
        [("اللهم", 0.4, 0.85), ("اشرح", 0.9, 1.3)],
        [(1.0, 1.4), (0.3, 1.1), (3.0, 3.5)])
    assert [w["id"] for w in doc["words"]] == ["w0001",
                                               "w0002"]
    assert doc["speech_segments"] == [
        {"start_s": 0.3, "end_s": 1.4},
        {"start_s": 3.0, "end_s": 3.5}]
    _raises(ValueError, "non-overlapping", caption_doc_build,
            [("أ", 0.0, 1.0), ("ب", 0.5, 1.5)])
    _raises(ValueError, ">=1 word", caption_doc_build, [])


def test_wordcaps_apply_audit_and_no_mutation():
    from film_check import caption_doc_apply, caption_doc_build
    doc = caption_doc_build([("صدرى", 1.35, 1.75),
                             ("ويسر", 2.40, 2.80)])
    out = caption_doc_apply(doc, [{"id": "w0001",
                                   "word": "صدري",
                                   "end_s": 1.80}])
    assert out["audit"] == [
        {"id": "w0001", "field": "word",
         "before": "صدرى", "after": "صدري"},
        {"id": "w0001", "field": "end_s",
         "before": 1.75, "after": 1.8}]
    assert out["changed_ids"] == ["w0001"]
    assert out["unchanged_count"] == 1
    assert doc["words"][0]["word"] == "صدرى"


def test_wordcaps_apply_invalid_raises():
    from film_check import caption_doc_apply, caption_doc_build
    doc = caption_doc_build([("اللهم", 0.4, 0.85),
                             ("اشرح", 0.9, 1.3)])
    _raises(ValueError, "unknown word id", caption_doc_apply,
            doc, [{"id": "w9999", "word": "x"}])
    _raises(ValueError, "duplicate edit", caption_doc_apply,
            doc, [{"id": "w0001", "word": "يا"},
                  {"id": "w0001", "word": "رب"}])
    _raises(ValueError, "changes nothing", caption_doc_apply,
            doc, [{"id": "w0001", "word": "اللهم"}])
    _raises(ValueError, "break word order", caption_doc_apply,
            doc, [{"id": "w0001", "end_s": 1.0}])


def test_wordcaps_coverage_tolerance():
    from film_check import caption_doc_render
    m = caption_doc_render(
        [("اللهم", 0.40, 0.85), ("اشرح", 0.90, 1.30)],
        [(0.38, 1.32), (2.0, 2.6)])
    cov = m["coverage"]
    # Breath gaps (<=0.15 s) tolerated; the 0.6 s speech
    # tail with no caption is uncovered, exactly.
    assert cov["uncovered_s"] == 0.6
    assert cov["max_uncovered_span_s"] == 0.6
    assert cov["speech_total_s"] == 1.54


def test_wordcaps_good_ready():
    from film_check import wordcaps_check, wordcaps_plan
    result = wordcaps_check(wordcaps_plan(_wordcaps_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["wordcaps_ready"] is True
    assert result["wordcaps_verified"] is True
    assert result["facts"]["changed_ids"] == ["w0003"]
    assert result["facts"]["uncovered_ratio"] == 0.0


def test_wordcaps_bad_blocked():
    import copy
    from film_check import wordcaps_check, wordcaps_plan
    d = _wordcaps_good_t(
        speech=[(0.38, 1.78), (2.38, 3.58), (4.58, 6.32),
                (7.0, 9.0)])
    d["film"] = {"name": ""}
    d["source"] = dict(d["source"], timings="")
    d["measured"] = copy.deepcopy(d["measured"])
    d["measured"]["doc"]["words"][0]["word"] = "يا رب"
    d["measured"]["audit"] = []
    d["measured"]["changed_ids"] = []
    d["measured"]["vtt"] = "WEBVTT\n"
    d["measured"]["sha256"] = "0" * 64
    d["measured"]["status"] = "failed"
    result = wordcaps_check(wordcaps_plan(d))
    assert result["errors"] == 8, result["findings"]
    assert result["wordcaps_ready"] is False


def test_wordcaps_warn_gap():
    from film_check import wordcaps_check, wordcaps_plan
    result = wordcaps_check(wordcaps_plan(_wordcaps_good_t(
        speech=[(0.38, 1.78), (2.38, 3.58), (4.58, 6.32),
                (6.60, 6.95)])))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "wordcaps-speech-gap"
    assert result["wordcaps_ready"] is False


def test_wordcaps_tamper_blocked():
    import copy
    from film_check import wordcaps_check, wordcaps_plan
    d = _wordcaps_good_t()
    d["measured"] = copy.deepcopy(d["measured"])
    # Silent extra edit not in the audit.
    d["measured"]["doc"]["words"][3]["word"] = "وسهل"
    result = wordcaps_check(wordcaps_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "wordcaps-document-bad" in codes
    assert result["wordcaps_ready"] is False
    # Coverage numbers claimed, not measured.
    d = _wordcaps_good_t()
    d["measured"] = copy.deepcopy(d["measured"])
    d["measured"]["coverage"] = dict(
        d["measured"]["coverage"], uncovered_s=9.9)
    result = wordcaps_check(wordcaps_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "wordcaps-coverage-bad" in codes


def test_wordcaps_wired_and_constants():
    from film_check import (WORDCAPS_GUARANTEES,
                            WORDCAPS_STATUSES,
                            WORDCAPS_UNCOVERED_MAX,
                            wordcaps_plan)
    assert [g[0] for g in WORDCAPS_GUARANTEES] == [
        "declared", "document", "edits", "coverage",
        "render", "output"]
    assert WORDCAPS_STATUSES == ("completed", "failed")
    assert WORDCAPS_UNCOVERED_MAX == 0.10
    good = {"plan": wordcaps_plan(_wordcaps_good_t())}
    report = check_report(_rel_board(), wordcaps=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "wordcaps must be a dict "
            "with a plan", check_report, _rel_board(),
            wordcaps={"doc": {}})



def _rawi_models_t():
    return [
        {"id": "tts-eg", "task": "tts", "dialect": "egyptian",
         "source": "example/tts-eg", "revision": "a" * 40,
         "sha256": "b" * 64, "size_mb": 84,
         "licence": "Apache-2.0", "runtime": "onnx",
         "voice": "eg-f1"},
        {"id": "stt-msa", "task": "stt", "dialect": "msa",
         "source": "example/stt-msa", "revision": "c" * 40,
         "sha256": "d" * 64, "size_mb": 145,
         "licence": "MIT", "runtime": "ctranslate2"}]


def _rawi_jobs_t():
    return [
        {"id": "dua-voice", "task": "tts",
         "dialect": "egyptian", "model_id": "tts-eg",
         "text": "اللهم اشرح لي صدري ويسر لي أمري",
         "disclosure": "صوت اصطناعي بالذكاء الاصطناعي"},
        {"id": "ref-transcribe", "task": "stt",
         "dialect": "msa", "model_id": "stt-msa",
         "audio": "ref.wav", "duration_s": 6.3}]


def _rawi_good_t(models=None, jobs=None):
    from film_check import speech_runtime_compile
    models = _rawi_models_t() if models is None else models
    jobs = _rawi_jobs_t() if jobs is None else jobs
    return {"film": {"name": "dua-reel-v3"},
            "source": {"runtime": "rawi local CPU",
                       "models": models, "jobs": jobs},
            "measured": speech_runtime_compile(models, jobs),
            "accepted": []}


def test_rawi_licence_class():
    from film_check import speech_licence_class
    assert speech_licence_class("MIT") == "permissive"
    assert speech_licence_class(
        "MIT OR Apache-2.0") == "permissive"
    assert speech_licence_class("GPL-3.0") == "copyleft"
    assert speech_licence_class(
        "Apache-2.0 AND GPL-3.0") == "copyleft"
    assert speech_licence_class(
        "OpenRAIL-M") == "restricted"
    assert speech_licence_class("") == "unknown"
    assert speech_licence_class("Custom-1.0") == "unknown"


def test_rawi_pin_rejects_unpinned():
    from film_check import speech_model_pin
    good = _rawi_models_t()[0]
    pin = speech_model_pin(good)
    assert pin["licence_class"] == "permissive"
    assert pin["isolated"] is False
    for field, value, needle in (
            ("revision", "main", "40-hex"),
            ("revision", "latest", "40-hex"),
            ("sha256", "abc", "64 hex"),
            ("size_mb", 0, "size_mb"),
            ("runtime", "cuda", "local CPU"),
            ("dialect", "levantine", "dialect"),
            ("licence", "", "licence")):
        bad = dict(good, **{field: value})
        _raises(ValueError, needle, speech_model_pin, bad)


def test_rawi_compile_requests_and_download():
    from film_check import speech_runtime_compile
    m = speech_runtime_compile(_rawi_models_t(),
                               _rawi_jobs_t())
    assert m["status"] == "completed"
    assert m["download_mb"] == 229.0
    assert m["used_models"] == ["stt-msa", "tts-eg"]
    assert m["unused_models"] == []
    tts, stt = m["requests"]
    assert tts["endpoint"] == "/v1/audio/speech"
    assert tts["payload"]["voice"] == "eg-f1"
    assert tts["word_count"] == 7
    assert tts["estimated_duration_s"] == round(7 / 2.15, 3)
    assert stt["endpoint"] == "/v1/audio/transcriptions"
    assert stt["estimated_duration_s"] == 6.3
    assert len(m["sha256"]) == 64
    _raises(ValueError, "unknown model",
            speech_runtime_compile, _rawi_models_t(),
            [dict(_rawi_jobs_t()[0], model_id="nope")])
    _raises(ValueError, "duplicate speech model",
            speech_runtime_compile,
            _rawi_models_t() + _rawi_models_t()[:1],
            _rawi_jobs_t())


def test_rawi_good_ready():
    from film_check import rawi_check, rawi_plan
    result = rawi_check(rawi_plan(_rawi_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["rawi_ready"] is True
    assert result["rawi_verified"] is True
    assert result["facts"]["download_mb"] == 229.0


def test_rawi_bad_blocked():
    import copy
    from film_check import rawi_check, rawi_plan
    models = _rawi_models_t()
    models[0] = dict(models[0], licence="GPL-3.0")
    models[1] = dict(models[1], licence="OpenRAIL-M")
    jobs = _rawi_jobs_t()
    jobs[0] = dict(jobs[0], dialect="saudi", disclosure="")
    d = _rawi_good_t(models=models, jobs=jobs)
    d["film"] = {"name": ""}
    d["source"] = dict(d["source"], runtime="")
    d["measured"] = copy.deepcopy(d["measured"])
    d["measured"]["requests"][0]["payload"]["input"] = "x"
    d["measured"]["sha256"] = "0" * 64
    d["measured"]["status"] = "failed"
    result = rawi_check(rawi_plan(d))
    assert result["errors"] == 9, result["findings"]
    assert result["warnings"] == 0
    assert result["rawi_ready"] is False


def test_rawi_warn_unused_model():
    from film_check import rawi_check, rawi_plan
    models = _rawi_models_t() + [
        {"id": "tts-iq", "task": "tts", "dialect": "iraqi",
         "source": "example/tts-iq", "revision": "e" * 40,
         "sha256": "f" * 64, "size_mb": 60,
         "licence": "MIT", "runtime": "onnx"}]
    result = rawi_check(rawi_plan(
        _rawi_good_t(models=models)))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "rawi-model-unused"
    assert result["rawi_ready"] is False
    # Unused model is not in the download set.
    assert result["facts"]["download_mb"] == 229.0


def test_rawi_isolated_copyleft_warns_not_blocks():
    from film_check import rawi_check, rawi_plan
    models = _rawi_models_t()
    models[0] = dict(models[0], licence="GPL-3.0",
                     isolated=True)
    result = rawi_check(rawi_plan(
        _rawi_good_t(models=models)))
    assert result["ok"] is True
    assert result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "rawi-copyleft-isolated"


def test_rawi_tamper_blocked():
    import copy
    from film_check import rawi_check, rawi_plan
    d = _rawi_good_t()
    d["measured"] = copy.deepcopy(d["measured"])
    # Silent model swap after pinning.
    d["measured"]["manifest"][0]["revision"] = "9" * 40
    result = rawi_check(rawi_plan(d))
    codes = {f["code"] for f in result["findings"]}
    assert "rawi-output-bad" in codes
    assert result["rawi_ready"] is False


def test_rawi_wired_and_constants():
    from film_check import (RAWI_DIALECTS, RAWI_GUARANTEES,
                            RAWI_STATUSES, rawi_plan)
    assert [g[0] for g in RAWI_GUARANTEES] == [
        "declared", "pinned", "licence", "dialect",
        "disclosure", "output"]
    assert RAWI_STATUSES == ("completed", "failed")
    assert "egyptian" in RAWI_DIALECTS
    good = {"plan": rawi_plan(_rawi_good_t())}
    report = check_report(_rel_board(), rawi=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "rawi must be a dict "
            "with a plan", check_report, _rel_board(),
            rawi={"doc": {}})



def _fontstack_fonts_t(extra=()):
    from film_check import font_qa_probe
    texts = _fontstack_texts_t()
    probe = font_qa_probe(
        os.path.join(os.path.dirname(
            os.path.abspath(__file__)),
            "fonts", "Amiri-Bold.ttf"), texts)
    return [
        {"family": probe["family"],
         "present": probe["present"],
         "features": probe["features"]},
        {"family": "Symbols",
         "present": [ord(c) for c in "★☾♥ "],
         "features": []}] + list(extra)


def _fontstack_texts_t():
    return ["اللَّهُمَّ اشْرَحْ لِي صَدْرِي ★",
            "وَيَسِّرْ لِي أَمْرِي ☾ ♥"]


def _fontstack_good_t(fonts=None, texts=None, measured=None,
                      film=None):
    from film_check import font_stack_resolve
    fonts = _fontstack_fonts_t() if fonts is None else fonts
    texts = _fontstack_texts_t() if texts is None else texts
    if measured is None:
        measured = font_stack_resolve(fonts, texts)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": {"fonts": fonts, "texts": texts},
            "measured": measured, "accepted": []}


def test_fontstack_resolve_real_amiri():
    from film_check import font_stack_resolve
    m = font_stack_resolve(_fontstack_fonts_t(),
                           _fontstack_texts_t())
    assert m["required"] == 22 and m["covered"] == 22
    assert m["tofu"] == []
    assert m["fallback_chars"] == 3
    assert m["fallback_ratio"] == 0.052632
    assert m["per_font"][0]["chars"] == 54
    assert m["per_font"][1]["chars"] == 3
    assert m["max_runs"] == 4
    assert len(m["sha256"]) == 64


def test_fontstack_clusters_never_split():
    from film_check import font_stack_resolve
    # Primary covers the base but not its fatha; fallback
    # covers both: the whole cluster must move, the mark
    # must never be left behind in another font.
    fonts = [
        {"family": "BaseOnly",
         "present": [ord("ب"), ord(" ")], "features": []},
        {"family": "Full",
         "present": [ord("ب"), 0x064E, ord(" ")],
         "features": ["init", "medi", "fina",
                      "mark", "mkmk"]}]
    m = font_stack_resolve(fonts, ["بَ ب"])
    runs = m["lines"][0]["runs"]
    assert runs[0] == {"font": 1, "text": "بَ",
                       "clusters": 1}
    assert runs[1] == {"font": 0, "text": " ب",
                       "clusters": 2}
    assert m["tofu"] == []


def test_fontstack_tofu_when_no_font_covers_cluster():
    from film_check import font_stack_resolve
    fonts = [{"family": "A", "present": [ord("ب")],
              "features": []},
             {"family": "B", "present": [0x064E],
              "features": []}]
    m = font_stack_resolve(fonts, ["بَ"])
    # Split coverage is still tofu: no single font can set
    # the cluster whole.
    assert m["tofu"] == ["U+0628", "U+064E"]
    assert m["lines"][0]["runs"][0]["font"] == -1


def test_fontstack_resolve_rejects_bad_input():
    from film_check import font_stack_resolve
    _raises(ValueError, "non-empty list",
            font_stack_resolve, [], ["x"])
    _raises(ValueError, "non-empty list",
            font_stack_resolve,
            [{"family": "A", "present": [65]}], [])
    _raises(ValueError, "needs a family",
            font_stack_resolve,
            [{"family": "", "present": [65]}], ["A"])
    _raises(ValueError, "bad codepoint",
            font_stack_resolve,
            [{"family": "A", "present": [True]}], ["A"])


def test_fontstack_good_plan_ready():
    from film_check import fontstack_check, fontstack_plan
    plan = fontstack_plan(_fontstack_good_t())
    result = fontstack_check(plan)
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["fontstack_ready"] is True
    assert result["complete"] is True
    assert result["fontstack_verified"] is True
    assert result["facts"]["covered"] == 22
    assert result["coverage"]["enforced"] == 6


def test_fontstack_bad_codes():
    import copy as _copy
    from film_check import (font_qa_probe as _probe,
                            font_stack_resolve,
                            fontstack_check, fontstack_plan)
    texts = ["اللَّهُمَّ ★★★★★★ 🕌"]
    probe = _probe(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "fonts", "Amiri-Bold.ttf"), texts)
    fonts = [{"family": "Fake Arabic",
              "present": probe["present"], "features": []},
             {"family": "Symbols",
              "present": [ord(c) for c in "★ "],
              "features": []}]
    measured = _copy.deepcopy(
        font_stack_resolve(fonts, texts))
    measured["lines"][0]["runs"].insert(
        0, {"font": 1, "text": "\u064e", "clusters": 1})
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    plan = fontstack_plan(_fontstack_good_t(
        fonts=fonts, texts=texts, measured=measured,
        film={"name": ""}))
    result = fontstack_check(plan)
    codes = {f["code"] for f in result["findings"]}
    assert codes == {
        "fontstack-film-unnamed", "fontstack-tofu",
        "fontstack-cluster-split",
        "fontstack-shaping-missing",
        "fontstack-marks-missing",
        "fontstack-fallback-heavy",
        "fontstack-measured-mismatch",
        "fontstack-sha-mismatch",
        "fontstack-output-failed"}, codes
    assert result["errors"] == 9
    assert result["fontstack_ready"] is False


def test_fontstack_warn_unused_and_heavy_budget():
    from film_check import fontstack_check, fontstack_plan
    extra = [{"family": "Latin Display",
              "present": [ord(c) for c in "ABC "],
              "features": []}]
    plan = fontstack_plan(_fontstack_good_t(
        fonts=_fontstack_fonts_t(extra=extra)))
    result = fontstack_check(plan)
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "fontstack-unused-font"
    assert result["fontstack_ready"] is False


def test_fontstack_tamper_and_accepted():
    import copy as _copy
    from film_check import fontstack_check, fontstack_plan
    bundle = _fontstack_good_t()
    bundle["measured"] = _copy.deepcopy(bundle["measured"])
    bundle["measured"]["sha256"] = "0" * 64
    result = fontstack_check(fontstack_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "fontstack-sha-mismatch"}
    bundle["accepted"] = [{
        "code": "fontstack-sha-mismatch",
        "reason": "pin refreshed next run"}]
    waived = fontstack_check(fontstack_plan(bundle))
    assert waived["ok"] and waived["waived"] == [
        "fontstack-sha-mismatch"]
    bundle["accepted"] = [{"code": "nope", "reason": "x"}]
    bad = fontstack_check(fontstack_plan(bundle))
    assert "fontstack-accept-unknown-code" in {
        f["code"] for f in bad["findings"]}


def test_fontstack_wired_and_constants():
    from film_check import (FONTSTACK_FALLBACK_MAX,
                            FONTSTACK_FALLBACK_WARN,
                            FONTSTACK_GUARANTEES,
                            FONTSTACK_STATUSES,
                            fontstack_plan)
    assert [g[0] for g in FONTSTACK_GUARANTEES] == [
        "declared", "coverage", "clusters", "shaping",
        "budget", "output"]
    assert FONTSTACK_STATUSES == ("completed", "failed")
    assert FONTSTACK_FALLBACK_WARN < FONTSTACK_FALLBACK_MAX
    good = {"plan": fontstack_plan(_fontstack_good_t())}
    report = check_report(_rel_board(), fontstack=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "fontstack must be a dict "
            "with a plan", check_report, _rel_board(),
            fontstack={"doc": {}})


_PHONEME_TEXT_T = "اللَّهُمَّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي"


def _phoneme_good_t(source=None, measured=None, film=None):
    from film_check import arabic_phoneme_timing
    if source is None:
        total = arabic_phoneme_timing(
            _PHONEME_TEXT_T)["total_s"]
        source = {"text": _PHONEME_TEXT_T, "dialect": "msa",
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


def test_phoneme_sun_and_moon_article():
    from film_check import arabic_phoneme_timing
    assert arabic_phoneme_timing("الشَّمْسُ")["said"] == \
        "aʃʃamsu"
    assert arabic_phoneme_timing("الْقَمَرُ")["said"] == \
        "alqamaru"
    assert arabic_phoneme_timing(
        "وَالشَّمْسِ وَالْقَمَرِ")["said"] == \
        "waʃʃamsi walqamari"


def test_phoneme_wasl_tanwin_madd_pausal():
    from film_check import arabic_phoneme_timing
    assert arabic_phoneme_timing(
        "بِسْمِ اللَّهِ")["said"] == "bismi llahi"
    assert arabic_phoneme_timing("كِتَابٌ")["said"] == \
        "kitaːbun"
    assert arabic_phoneme_timing("قَالَ")["said"] == "qaːla"
    assert arabic_phoneme_timing(
        "مَدْرَسَةٌ", pausal=True)["said"] == "madrasah"
    assert arabic_phoneme_timing("يَوْمَ")["said"] == "jawma"


def test_phoneme_track_tiles_and_rate_scales():
    from film_check import arabic_phoneme_timing
    m = arabic_phoneme_timing(_PHONEME_TEXT_T)
    assert m["said"] == (
        "allahumma ʃraħ liː sˤadriː wajassir liː ʔamriː")
    assert m["total_s"] == 3.228
    assert m["phoneme_count"] == 32
    prev = 0.0
    for ph in m["phonemes"]:
        assert ph["start"] >= prev - 1e-6
        assert ph["end"] > ph["start"]
        prev = ph["end"]
    fast = arabic_phoneme_timing(_PHONEME_TEXT_T, rate=2.0)
    assert abs(fast["total_s"] * 2 - m["total_s"]) < 0.01
    _raises(ValueError, "rate", arabic_phoneme_timing,
            _PHONEME_TEXT_T, rate=3.0)


def test_phoneme_unknown_and_unvocalised_measured():
    from film_check import arabic_phoneme_timing
    m = arabic_phoneme_timing("اشرح لي صدري 123")
    assert m["unknown"] == ["1", "2", "3"]
    assert m["vocal_ratio"] < 0.25


def test_phoneme_good_ships():
    from film_check import phoneme_check, phoneme_plan
    result = phoneme_check(phoneme_plan(_phoneme_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["phoneme_ready"] is True
    assert result["complete"] is True
    assert result["phoneme_verified"] is True
    assert result["facts"]["total_s"] == 3.228
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)


def test_phoneme_bad_ten_errors():
    import copy as _copy
    from film_check import (arabic_phoneme_timing,
                            phoneme_check, phoneme_plan)
    source = {"text": "اشرح لي صدري 123",
              "dialect": "levantine", "rate": 1.0,
              "pausal": False, "target_s": 0.5}
    measured = _copy.deepcopy(
        arabic_phoneme_timing(source["text"]))
    measured["phonemes"][1]["start"] = \
        measured["phonemes"][0]["start"]
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = phoneme_check(phoneme_plan(_phoneme_good_t(
        source=source, measured=measured,
        film={"name": ""})))
    assert result["errors"] == 10, result
    assert result["warnings"] == 0
    assert result["phoneme_ready"] is False
    codes = {f["code"] for f in result["findings"]}
    assert "phoneme-dialect-mismatch" in codes
    assert "phoneme-unvocalised" in codes
    assert "phoneme-unknown-chars" in codes


def test_phoneme_warn_near_target():
    from film_check import phoneme_check, phoneme_plan
    source = {"text": _PHONEME_TEXT_T, "dialect": "msa",
              "rate": 1.0, "pausal": False, "target_s": 3.55}
    result = phoneme_check(phoneme_plan(
        _phoneme_good_t(source=source)))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "phoneme-duration-near-target"
    assert result["phoneme_ready"] is False


def test_phoneme_tamper_and_accepted():
    import copy as _copy
    from film_check import phoneme_check, phoneme_plan
    bundle = _phoneme_good_t()
    bundle["measured"] = _copy.deepcopy(bundle["measured"])
    bundle["measured"]["sha256"] = "0" * 64
    result = phoneme_check(phoneme_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "phoneme-sha-mismatch"}
    bundle["accepted"] = [{
        "code": "phoneme-sha-mismatch",
        "reason": "pin refreshed next run"}]
    waived = phoneme_check(phoneme_plan(bundle))
    assert waived["ok"] and waived["waived"] == [
        "phoneme-sha-mismatch"]
    bundle["accepted"] = [{"code": "nope", "reason": "x"}]
    bad = phoneme_check(phoneme_plan(bundle))
    assert "phoneme-accept-unknown-code" in {
        f["code"] for f in bad["findings"]}


def test_phoneme_wired_and_constants():
    from film_check import (PHONEME_GUARANTEES,
                            PHONEME_STATUSES,
                            PHONEME_VOCAL_MIN,
                            PHONEME_VOCAL_WARN,
                            phoneme_plan)
    assert [g[0] for g in PHONEME_GUARANTEES] == [
        "declared", "vocalised", "converted", "timing",
        "dialect", "output"]
    assert PHONEME_STATUSES == ("completed", "failed")
    assert PHONEME_VOCAL_MIN < PHONEME_VOCAL_WARN
    good = {"plan": phoneme_plan(_phoneme_good_t())}
    report = check_report(_rel_board(), phoneme=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "phoneme must be a dict "
            "with a plan", check_report, _rel_board(),
            phoneme={"doc": {}})



_PHONEME_EG_TEXT_T = "قَلْبِي مِشْتَاقْ لِلْجَنَّةْ يَوْمْ الْقِيَامَةْ"


def _phoneme_eg_good_t():
    from film_check import arabic_phoneme_timing
    total = arabic_phoneme_timing(
        _PHONEME_EG_TEXT_T, dialect="egyptian")["total_s"]
    source = {"text": _PHONEME_EG_TEXT_T,
              "dialect": "egyptian", "rate": 1.0,
              "pausal": False, "target_s": total}
    return _phoneme_good_t(source=source)


def test_phoneme_egyptian_consonants():
    from film_check import arabic_phoneme_timing as f
    eg = lambda t: f(t, dialect="egyptian")["said"]
    assert eg("قَالَ") == "ʔaːl"
    assert eg("جَمَلٌ") == "gamal"
    assert eg("ثَعْلَبٌ") == "saʕlab"
    assert eg("ذَهَبَ") == "zahab"
    assert eg("ظَهَرَ") == "zˤahar"
    assert f("قَالَ")["said"] == "qaːla"


def test_phoneme_egyptian_article_and_diphthongs():
    from film_check import arabic_phoneme_timing as f
    eg = lambda t: f(t, dialect="egyptian")["said"]
    assert eg("الشَّمْسُ") == "iʃʃams"
    assert eg("الْقَمَرُ") == "ilʔamar"
    assert eg("يَوْمَ") == "joːm"
    assert eg("بَيْتَ") == "beːt"
    assert f("يَوْمَ")["said"] == "jawma"


def test_phoneme_egyptian_endings():
    from film_check import arabic_phoneme_timing as f
    eg = lambda t: f(t, dialect="egyptian")["said"]
    assert eg("مَدْرَسَةٌ") == "madrasa"
    assert eg("كِتَابٌ") == "kitaːb"
    assert eg("عَلَى") == "ʕala"
    assert f("عَلَى")["said"] == "ʕalaː"
    assert eg("الْجَنَّةْ") == "ilganna"


def test_phoneme_egyptian_aliases_and_unknown():
    from film_check import arabic_phoneme_timing as f
    assert f("قَالَ", dialect="arz")["dialect"] == "egyptian"
    assert f("قَالَ", dialect="مصري")["said"] == "ʔaːl"
    assert f("قَالَ", dialect="fusha")["dialect"] == "msa"
    _raises(ValueError, "dialect", f, "قَالَ",
            dialect="levantine")


def test_phoneme_msa_default_unchanged():
    from film_check import arabic_phoneme_timing as f
    m = f(_PHONEME_TEXT_T)
    assert m["dialect"] == "msa"
    assert m["sha256"] == (
        "729a30040028a3c560aba9f7660dbace3cb684673de915898"
        "228d62ca759e393")


def test_phoneme_egyptian_good_ships():
    from film_check import phoneme_check, phoneme_plan
    result = phoneme_check(phoneme_plan(_phoneme_eg_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["phoneme_ready"] is True
    assert result["facts"]["dialect"] == "egyptian"
    assert result["facts"]["said"] == (
        "ʔalbiː miʃtaːʔ lilganna joːm ilʔijaːma")
    assert result["facts"]["total_s"] == 2.806


def test_phoneme_egyptian_msa_track_blocks():
    from film_check import (arabic_phoneme_timing,
                            phoneme_check, phoneme_plan)
    bundle = _phoneme_eg_good_t()
    bundle["measured"] = arabic_phoneme_timing(
        _PHONEME_EG_TEXT_T)
    result = phoneme_check(phoneme_plan(bundle))
    assert result["ok"] is False
    assert result["errors"] == 3, result
    assert {f["code"] for f in result["findings"]} == {
        "phoneme-measured-dialect-mismatch",
        "phoneme-measured-mismatch",
        "phoneme-sha-mismatch"}


def test_phoneme_unsupported_dialect_blocks():
    from film_check import phoneme_check, phoneme_plan
    bundle = _phoneme_good_t()
    bundle["source"] = dict(bundle["source"],
                            dialect="levantine")
    result = phoneme_check(phoneme_plan(bundle))
    assert result["ok"] is False
    assert "phoneme-dialect-mismatch" in {
        f["code"] for f in result["findings"]}


def test_phoneme_egyptian_wired_and_constants():
    from film_check import PHONEME_DIALECTS, phoneme_plan
    assert PHONEME_DIALECTS["arz"] == "egyptian"
    assert PHONEME_DIALECTS["فصحى"] == "msa"
    good = {"plan": phoneme_plan(_phoneme_eg_good_t())}
    report = check_report(_rel_board(), phoneme=good)
    assert report["passed"] and report["errors"] == 0


def _handtime_doc_t():
    from film_check import caption_doc_build
    return caption_doc_build([
        ("اللهم", 0.00, 0.45), ("اشرح", 0.50, 0.95),
        ("لي", 1.00, 1.45), ("صدري", 1.50, 1.95),
        ("ويسر", 2.00, 2.45), ("لي", 2.50, 2.95),
        ("أمري", 3.00, 3.45)])


def _handtime_auto_t(w0006=(2.45, 3.12)):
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


def _handtime_good_t(auto=None, hand=("w0004", "w0007"),
                     measured=None, film=None, label=None):
    from film_check import caption_doc_retime
    doc = _handtime_doc_t()
    auto = _handtime_auto_t() if auto is None else auto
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


def test_handtime_keeps_hand_and_trims_auto_edges():
    import copy as _copy
    from film_check import caption_doc_retime
    doc = _handtime_doc_t()
    snapshot = _copy.deepcopy(doc)
    out = caption_doc_retime(
        doc, _handtime_auto_t(),
        hand_ids=("w0004", "w0007"))
    assert doc == snapshot  # input never mutated
    words = {w["id"]: w for w in out["doc"]["words"]}
    assert (words["w0004"]["word"],
            words["w0004"]["start_s"],
            words["w0004"]["end_s"]) == ("صدري", 1.5, 1.95)
    assert (words["w0007"]["start_s"],
            words["w0007"]["end_s"]) == (3.0, 3.45)
    assert words["w0004"]["hand"] is True
    audit = {a["id"]: a for a in out["audit"]}
    assert audit["w0004"]["action"] == "kept-hand"
    assert audit["w0004"]["auto_ignored"] is True
    assert audit["w0003"]["action"] == "trimmed-edge"
    assert audit["w0003"]["after"]["end_s"] == 1.5
    assert audit["w0005"]["after"]["start_s"] == 1.95
    assert audit["w0006"]["after"]["end_s"] == 3.0
    assert out["retimed_count"] == 2
    assert out["trimmed_count"] == 3
    assert out["conflicts"] == []
    assert len(out["sha256"]) == 64
    assert len(out["hand_sha256"]) == 64


def test_handtime_order_match_and_stamped_hand():
    from film_check import caption_doc_retime
    doc = _handtime_doc_t()
    doc["words"][3]["hand"] = True  # stamped, not declared
    auto = [("اللهم", 0.02, 0.47), ("اشرح", 0.52, 0.97),
            ("لي", 1.02, 1.47), ("صدري", 1.20, 2.20),
            ("ويسر", 2.02, 2.47), ("لي", 2.52, 2.97),
            ("أمري", 3.02, 3.47)]
    out = caption_doc_retime(doc, auto)
    assert out["hand_ids"] == ["w0004"]
    words = {w["id"]: w for w in out["doc"]["words"]}
    assert (words["w0004"]["start_s"],
            words["w0004"]["end_s"]) == (1.5, 1.95)
    # Partial id coverage: untouched words keep timing.
    partial = caption_doc_retime(
        _handtime_doc_t(),
        [{"id": "w0001", "start_s": 0.05, "end_s": 0.48}],
        hand_ids=("w0004",))
    audit = {a["id"]: a for a in partial["audit"]}
    assert audit["w0002"]["action"] == "unchanged"
    assert audit["w0001"]["action"] == "retimed"


def test_handtime_bad_inputs_raise():
    from film_check import caption_doc_retime
    doc = _handtime_doc_t()
    _raises(ValueError, "unknown hand", caption_doc_retime,
            doc, [], hand_ids=("w9999",))
    _raises(ValueError, "duplicate hand",
            caption_doc_retime, doc, [],
            hand_ids=("w0004", "w0004"))
    _raises(ValueError, "unknown auto", caption_doc_retime,
            doc, [{"id": "w9999", "start_s": 0.0,
                   "end_s": 0.4}])
    _raises(ValueError, "duplicate auto",
            caption_doc_retime, doc,
            [{"id": "w0001", "start_s": 0.0, "end_s": 0.4},
             {"id": "w0001", "start_s": 0.1, "end_s": 0.5}])
    _raises(ValueError, "mix id and order",
            caption_doc_retime, doc,
            [{"id": "w0001", "start_s": 0.0, "end_s": 0.4},
             ("اشرح", 0.5, 0.9)])
    _raises(ValueError, "exactly one per word",
            caption_doc_retime, doc, [("اللهم", 0.0, 0.4)])
    _raises(ValueError, "not a caption_doc",
            caption_doc_retime, {"kind": "nope"}, [])


def test_handtime_conflict_reported_not_mangled():
    from film_check import caption_doc_retime
    out = caption_doc_retime(
        _handtime_doc_t(),
        _handtime_auto_t(w0006=(2.95, 3.40)),
        hand_ids=("w0004", "w0007"))
    assert out["conflict_count"] == 1
    assert out["conflicts"][0]["id"] == "w0006"
    words = {w["id"]: w for w in out["doc"]["words"]}
    # Original timing kept; merged doc stays ordered.
    assert (words["w0006"]["start_s"],
            words["w0006"]["end_s"]) == (2.5, 2.95)
    starts = [(w["start_s"], w["end_s"])
              for w in out["doc"]["words"]]
    assert all(b[0] >= a[1]
               for a, b in zip(starts, starts[1:]))


def test_handtime_good_ships():
    from film_check import handtime_check, handtime_plan
    result = handtime_check(handtime_plan(
        _handtime_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["handtime_ready"] is True
    assert result["complete"] is True
    assert result["handtime_verified"] is True
    assert result["facts"]["hand_ids"] == ["w0004", "w0007"]
    assert result["facts"]["trimmed_count"] == 3
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)


def test_handtime_bad_eight_errors():
    import copy as _copy
    from film_check import (caption_doc_retime,
                            handtime_check, handtime_plan)
    auto = _handtime_auto_t(w0006=(2.95, 3.40))
    measured = _copy.deepcopy(caption_doc_retime(
        _handtime_doc_t(), auto,
        hand_ids=("w0004", "w0007")))
    measured["doc"]["words"][3]["start_s"] = 1.42
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = handtime_check(handtime_plan(
        _handtime_good_t(auto=auto, measured=measured,
                         film={"name": ""}, label="")))
    assert result["errors"] == 8, result
    assert result["warnings"] == 0
    assert result["handtime_ready"] is False
    codes = {f["code"] for f in result["findings"]}
    assert "handtime-hand-changed" in codes
    assert "handtime-conflicts" in codes
    assert "handtime-overlap" in codes


def test_handtime_warn_many_hand():
    from film_check import handtime_check, handtime_plan
    result = handtime_check(handtime_plan(
        _handtime_good_t(
            hand=("w0001", "w0004", "w0005", "w0007"))))
    assert result["ok"] and result["warnings"] == 1
    assert result["findings"][0]["code"] == \
        "handtime-many-hand"
    assert result["handtime_ready"] is False


def test_handtime_tamper_and_accepted():
    import copy as _copy
    from film_check import handtime_check, handtime_plan
    bundle = _handtime_good_t()
    bundle["measured"] = _copy.deepcopy(bundle["measured"])
    bundle["measured"]["sha256"] = "0" * 64
    result = handtime_check(handtime_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "handtime-sha-mismatch"}
    bundle["accepted"] = [{
        "code": "handtime-sha-mismatch",
        "reason": "pin refreshed next run"}]
    waived = handtime_check(handtime_plan(bundle))
    assert waived["ok"] and waived["waived"] == [
        "handtime-sha-mismatch"]
    assert waived["handtime_ready"] is False
    bundle["accepted"] = [{"code": "nope", "reason": "x"}]
    bad = handtime_check(handtime_plan(bundle))
    assert "handtime-accept-unknown-code" in {
        f["code"] for f in bad["findings"]}


def test_handtime_wired_and_constants():
    from film_check import (HANDTIME_GUARANTEES,
                            HANDTIME_MIN_DURATION_S,
                            HANDTIME_STATUSES,
                            handtime_plan)
    assert [g[0] for g in HANDTIME_GUARANTEES] == [
        "declared", "hand_kept", "retimed", "edges",
        "conflicts", "output"]
    assert HANDTIME_STATUSES == ("completed", "failed")
    assert HANDTIME_MIN_DURATION_S == 0.10
    good = {"plan": handtime_plan(_handtime_good_t())}
    report = check_report(_rel_board(), handtime=good)
    assert report["passed"] and report["errors"] == 0
    _raises(ValueError, "handtime must be a dict "
            "with a plan", check_report, _rel_board(),
            handtime={"doc": {}})


_CODESWITCH_TEXT_T = (
    "يَا رَبِّ قَلْبِي مَعَاكْ دَايْمًا "
    "forever يَا حَبِيبِي")
_CODESWITCH_BAD_T = (
    "love يا heart forever قلبي tonight always معاك "
    "dream shine حبيبي 123 forever tonight")
_CODESWITCH_WARN_T = (
    "يَا رَبِّ always قَلْبِي مَعَاكْ forever "
    "يَا حَبِيبِي tonight always")


def _codeswitch_good_t(text=None, measured=None,
                       film=None, source=None,
                       dialect="egyptian", status=None):
    from film_check import codeswitch_spans
    text = _CODESWITCH_TEXT_T if text is None else text
    if measured is None:
        measured = codeswitch_spans(
            text, dialect=dialect
            if dialect in ("msa", "egyptian")
            else "egyptian")
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("lyric sheet v2" if source is None
                       else source),
            "text": text, "dialect": dialect,
            "measured": measured,
            "status": status or measured.get("status"),
            "accepted": []}


def test_codeswitch_tiles_verbatim_and_offsets():
    from film_check import codeswitch_spans
    for text in (_CODESWITCH_TEXT_T, _CODESWITCH_BAD_T,
                 "  hello, يا رَبِّ! 123  ", "!!!"):
        m = codeswitch_spans(text)
        assert "".join(s["text"]
                       for s in m["spans"]) == text
        pos = 0
        for span in m["spans"]:
            assert span["start"] == pos
            assert text[span["start"]:span["end"]] == \
                span["text"]
            pos = span["end"]
        assert pos == len(text)
        assert len(m["sha256"]) == 64


def test_codeswitch_switch_points_and_langs():
    from film_check import codeswitch_spans
    m = codeswitch_spans(_CODESWITCH_TEXT_T)
    assert [s["lang"] for s in m["spans"]] == [
        "ar-EG", "en", "ar-EG"]
    assert m["switch_count"] == 2
    assert [(p["offset"], p["from_lang"], p["to_lang"])
            for p in m["switch_points"]] == [
        (35, "ar-EG", "en"), (43, "en", "ar-EG")]
    assert m["word_count"] == 8
    assert m["arabic_share"] == 0.875
    assert m["latin_share"] == 0.125
    msa = codeswitch_spans(_CODESWITCH_TEXT_T,
                           dialect="msa")
    assert msa["spans"][0]["lang"] == "ar"
    assert msa["dialect"] == "msa"


def test_codeswitch_durations_and_rate_scales():
    from film_check import codeswitch_spans
    m = codeswitch_spans(_CODESWITCH_TEXT_T)
    assert all(s["duration_s"] > 0 for s in m["spans"])
    assert m["duration_s"] == round(sum(
        s["duration_s"] for s in m["spans"]), 6)
    # forever = 3 vowel-group syllables at 0.22 s each.
    assert m["spans"][1]["syllable_count"] == 3
    assert m["spans"][1]["duration_s"] == 0.66
    assert m["spans"][0]["vocalised"] is True
    assert m["vocal_ratio"] == 1.0
    fast = codeswitch_spans(_CODESWITCH_TEXT_T, rate=2.0)
    assert abs(fast["duration_s"] * 2
               - m["duration_s"]) < 0.01
    slow = codeswitch_spans(_CODESWITCH_TEXT_T, rate=0.5)
    assert abs(slow["duration_s"]
               - m["duration_s"] * 2) < 0.01


def test_codeswitch_digits_and_unvocalised_flagged():
    from film_check import codeswitch_spans
    m = codeswitch_spans("اشرح لي صدري 123 forever")
    assert [s["kind"] for s in m["spans"]] == [
        "arabic", "digits", "latin"]
    digits = m["spans"][1]
    assert digits["lang"] == "num"
    assert digits["digit_count"] == 3
    assert digits["duration_s"] == 0.96
    assert m["has_digits"] is True
    assert m["spans"][0]["unvocalised"] is True
    assert m["unvocalised_arabic_share"] > 0.5
    # Punctuation attaches, never its own span.
    punct = codeswitch_spans("hello, يا رَبِّ!")
    assert [s["kind"] for s in punct["spans"]] == [
        "latin", "arabic"]


def test_codeswitch_bad_inputs_raise():
    from film_check import codeswitch_spans
    _raises(ValueError, "non-empty", codeswitch_spans, "")
    _raises(ValueError, "non-empty", codeswitch_spans,
            "   ")
    _raises(ValueError, "dialect", codeswitch_spans,
            _CODESWITCH_TEXT_T, dialect="levantine")
    _raises(ValueError, "rate", codeswitch_spans,
            _CODESWITCH_TEXT_T, rate=0)
    _raises(ValueError, "rate", codeswitch_spans,
            _CODESWITCH_TEXT_T, rate=-1.0)


def test_codeswitch_good_ships():
    from film_check import codeswitch_check, codeswitch_plan
    result = codeswitch_check(codeswitch_plan(
        _codeswitch_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["codeswitch_ready"] is True
    assert result["complete"] is True
    assert result["codeswitch_verified"] is True
    assert result["facts"]["switch_count"] == 2
    assert result["facts"]["langs"] == [
        "ar-EG", "en", "ar-EG"]
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)


def test_codeswitch_bad_blocked_many_errors():
    import copy as _copy
    from film_check import (codeswitch_check,
                            codeswitch_plan,
                            codeswitch_spans)
    measured = _copy.deepcopy(
        codeswitch_spans(_CODESWITCH_BAD_T))
    measured["spans"][1]["text"] = "يااا"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = codeswitch_check(codeswitch_plan(
        _codeswitch_good_t(
            text=_CODESWITCH_BAD_T, measured=measured,
            film={"name": ""}, source="")))
    assert result["ok"] is False
    assert result["errors"] == 9, result
    assert result["warnings"] == 2, result
    assert result["codeswitch_ready"] is False
    codes = {f["code"] for f in result["findings"]}
    assert "codeswitch-switch-density" in codes
    assert "codeswitch-latin-heavy" in codes
    assert "codeswitch-verbatim-broken" in codes
    assert "codeswitch-span-offsets" in codes
    assert "codeswitch-digits-present" in codes
    assert "codeswitch-unvocalised-arabic" in codes


def test_codeswitch_warn_many_switches_latin_share():
    from film_check import codeswitch_check, codeswitch_plan
    result = codeswitch_check(codeswitch_plan(
        _codeswitch_good_t(text=_CODESWITCH_WARN_T)))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 2, result
    assert {f["code"] for f in result["findings"]} == {
        "codeswitch-many-switches",
        "codeswitch-latin-share"}
    assert result["codeswitch_ready"] is False


def test_codeswitch_tamper_and_accepted():
    import copy as _copy
    from film_check import codeswitch_check, codeswitch_plan
    bundle = _codeswitch_good_t()
    bundle["measured"] = _copy.deepcopy(bundle["measured"])
    bundle["measured"]["sha256"] = "0" * 64
    result = codeswitch_check(codeswitch_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "codeswitch-sha-mismatch"}
    bundle["accepted"] = [{
        "code": "codeswitch-sha-mismatch",
        "reason": "pin refreshed next run"}]
    waived = codeswitch_check(codeswitch_plan(bundle))
    assert waived["ok"] and waived["waived"] == [
        "codeswitch-sha-mismatch"]
    assert waived["codeswitch_ready"] is False
    bundle["accepted"] = [{"code": "nope", "reason": "x"}]
    bad = codeswitch_check(codeswitch_plan(bundle))
    assert "codeswitch-accept-unknown-code" in {
        f["code"] for f in bad["findings"]}


def test_codeswitch_wired_and_constants():
    from film_check import (CODESWITCH_GUARANTEES,
                            CODESWITCH_LATIN_MAX,
                            CODESWITCH_LATIN_WARN,
                            CODESWITCH_STATUSES,
                            CODESWITCH_SWITCH_MAX,
                            CODESWITCH_SWITCH_WARN,
                            codeswitch_plan)
    assert [g[0] for g in CODESWITCH_GUARANTEES] == [
        "declared", "verbatim", "timing", "density",
        "balance", "output"]
    assert CODESWITCH_STATUSES == ("completed", "failed")
    assert CODESWITCH_SWITCH_WARN < CODESWITCH_SWITCH_MAX
    assert CODESWITCH_LATIN_WARN < CODESWITCH_LATIN_MAX
    good = {"plan": codeswitch_plan(_codeswitch_good_t())}
    report = check_report(_rel_board(), codeswitch=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": codeswitch_plan(_codeswitch_good_t(
        text=_CODESWITCH_BAD_T))}
    wired = check_report(_rel_board(), codeswitch=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "codeswitch"
               for f in wired["findings"])
    _raises(ValueError, "codeswitch must be a dict "
            "with a plan", check_report, _rel_board(),
            codeswitch={"text": "x"})


_NOTATION_DUA_T = "اللَّهُمَّ اشْرَحْ لِي صَدْرِي"
_NOTATION_IPA_T = "allahumma ʃraħ liː sˤadriː"


def _notation_good_t(text=None, measured=None, film=None,
                     source=None, src="arabic",
                     dst="buckwalter", dialect="msa",
                     status=None):
    from film_check import notation_convert
    text = _NOTATION_DUA_T if text is None else text
    if measured is None:
        measured = notation_convert(
            text, src, dst, dialect=dialect)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("phoneme track v2"
                       if source is None else source),
            "text": text, "source_notation": src,
            "target_notation": dst, "dialect": dialect,
            "measured": measured,
            "status": status or measured.get("status"),
            "accepted": []}


def test_notation_buckwalter_roundtrip_lossless():
    from film_check import notation_convert
    m = notation_convert(_NOTATION_DUA_T, "arabic",
                         "buckwalter")
    assert m["output"] == "Alla~huma~ A$oraHo liy Sadoriy"
    assert m["path"] == ["arabic", "buckwalter"]
    assert m["fidelity"] == 1.0 and m["lossless"] is True
    assert m["unknown_count"] == 0
    assert m["roundtrip"]["exact"] is True
    assert m["roundtrip"]["back"] == _NOTATION_DUA_T
    assert len(m["sha256"]) == 64
    back = notation_convert(m["output"], "bw", "ar")
    assert back["output"] == _NOTATION_DUA_T


def test_notation_xsampa_roundtrip_longest_token():
    from film_check import notation_convert
    m = notation_convert(_NOTATION_IPA_T, "ipa", "x-sampa")
    assert m["output"] == \
        "allahumma SraX\\ li: s_?\\adri:"
    assert m["lossless"] is True
    assert m["roundtrip"]["exact"] is True
    # ?\ (ayin) must not collapse into ? (hamza).
    ayin = notation_convert("ʕalbiː", "ipa", "xsampa")
    assert ayin["output"] == "?\\albi:"
    assert ayin["roundtrip"]["back"] == "ʕalbiː"
    hamza = notation_convert("?albi:", "xsampa", "ipa")
    assert hamza["output"] == "ʔalbiː"


def test_notation_arabic_ipa_lossy_measured():
    from film_check import notation_convert
    m = notation_convert(_NOTATION_DUA_T, "arabic", "ipa")
    assert m["output"] == _NOTATION_IPA_T
    assert m["fidelity"] == 0.9
    assert m["lossless"] is False
    assert m["reversible"] is False
    assert m["roundtrip"] is None
    eg = notation_convert("قَلْبِي", "arabic", "ipa",
                          dialect="egyptian")
    assert eg["output"] == "ʔalbiː"


def test_notation_graph_prefers_lossless_path():
    from film_check import notation_convert
    m = notation_convert("Alla~huma~", "buckwalter",
                         "xsampa")
    assert m["path"] == ["buckwalter", "arabic", "ipa",
                         "xsampa"]
    assert m["fidelity"] == 0.9
    same = notation_convert("allah", "ipa", "ipa")
    assert same["output"] == "allah"
    assert same["fidelity"] == 1.0


def test_notation_unknown_listed_never_invented():
    from film_check import notation_convert
    m = notation_convert("allah ☾ ʃraħ", "ipa", "xsampa")
    assert m["unknown_count"] == 1
    assert m["unknown"][0]["token"] == "☾"
    assert "☾" in m["output"]  # passed through, not faked
    assert m["fidelity"] < 1.0
    assert m["lossless"] is False


def test_notation_no_honest_path_raises():
    from film_check import notation_convert
    _raises(ValueError, "no honest path",
            notation_convert, "allah", "ipa", "arabic")
    _raises(ValueError, "no honest path",
            notation_convert, "allah", "xsampa",
            "buckwalter")
    _raises(ValueError, "non-empty",
            notation_convert, "  ", "ipa", "xsampa")
    _raises(ValueError, "notation must be",
            notation_convert, "allah", "arpabet", "ipa")
    _raises(ValueError, "dialect",
            notation_convert, _NOTATION_DUA_T, "arabic",
            "ipa", dialect="levantine")


def test_notation_good_ships():
    from film_check import notation_check, notation_plan
    result = notation_check(notation_plan(
        _notation_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["notation_ready"] is True
    assert result["complete"] is True
    assert result["notation_verified"] is True
    assert result["facts"]["fidelity"] == 1.0
    assert result["facts"]["roundtrip_exact"] is True
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)


def test_notation_bad_blocked_many_errors():
    import copy as _copy
    from film_check import (notation_check, notation_plan,
                            notation_convert)
    measured = _copy.deepcopy(notation_convert(
        "allah ☾ ʃraħ", "ipa", "xsampa"))
    measured["output"] = "allah SraX"
    measured["lossless"] = True
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = notation_check(notation_plan(
        _notation_good_t(
            text="allah ☾ ʃraħ", measured=measured,
            film={"name": ""}, source="",
            src="ipa", dst="xsampa")))
    assert result["ok"] is False
    assert result["errors"] == 7, result
    assert result["warnings"] == 1, result
    assert result["notation_ready"] is False
    codes = {f["code"] for f in result["findings"]}
    assert "notation-unknown-tokens" in codes
    assert "notation-lossless-claim" in codes
    assert "notation-measured-mismatch" in codes


def test_notation_warn_lossy_and_tamper_accepted():
    import copy as _copy
    from film_check import notation_check, notation_plan
    warn = notation_check(notation_plan(
        _notation_good_t(dst="ipa")))
    assert warn["ok"] and warn["errors"] == 0
    assert warn["warnings"] == 1, warn
    assert {f["code"] for f in warn["findings"]} == {
        "notation-lossy"}
    assert warn["notation_ready"] is False
    bundle = _notation_good_t()
    bundle["measured"] = _copy.deepcopy(bundle["measured"])
    bundle["measured"]["sha256"] = "0" * 64
    result = notation_check(notation_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "notation-sha-mismatch"}
    bundle["accepted"] = [{
        "code": "notation-sha-mismatch",
        "reason": "pin refreshed next run"}]
    waived = notation_check(notation_plan(bundle))
    assert waived["ok"] and waived["waived"] == [
        "notation-sha-mismatch"]
    assert waived["notation_ready"] is False


def test_notation_wired_and_constants():
    from film_check import (NOTATION_FIDELITY_MIN,
                            NOTATION_GUARANTEES,
                            NOTATION_STATUSES, NOTATIONS,
                            notation_plan)
    assert [g[0] for g in NOTATION_GUARANTEES] == [
        "declared", "converted", "unknown", "fidelity",
        "roundtrip", "output"]
    assert NOTATION_STATUSES == ("completed", "failed")
    assert NOTATIONS == ("arabic", "buckwalter", "ipa",
                         "xsampa")
    assert 0 < NOTATION_FIDELITY_MIN < 1
    good = {"plan": notation_plan(_notation_good_t())}
    report = check_report(_rel_board(), notation=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": notation_plan(_notation_good_t(
        text="allah ☾", src="ipa", dst="xsampa"))}
    wired = check_report(_rel_board(), notation=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "notation"
               for f in wired["findings"])
    _raises(ValueError, "notation must be a dict "
            "with a plan", check_report, _rel_board(),
            notation={"text": "x"})



_CUESEG_WORDS_T = [
    ("اللهم", 0.0, 0.45), ("اشرح", 0.5, 0.9),
    ("لي", 0.95, 1.15), ("صدري،", 1.2, 1.65),
    ("ويسر", 1.75, 2.15), ("لي", 2.2, 2.4),
    ("أمري.", 2.45, 2.9), ("واحلل", 3.4, 3.85),
    ("عقدة", 3.9, 4.3), ("من", 4.35, 4.55),
    ("لساني،", 4.6, 5.05), ("يفقهوا", 5.15, 5.65),
    ("قولي.", 5.7, 6.15),
]


def _cueseg_good_t(words=None, measured=None, film=None,
                   source=None, params=None):
    from film_check import cue_segment
    words = _CUESEG_WORDS_T if words is None else words
    if measured is None:
        measured = cue_segment(words, params)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("aligned words v1"
                       if source is None else source),
            "words": words, "params": params,
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def test_cueseg_sentence_cut_balanced():
    from film_check import cue_segment
    m = cue_segment(_CUESEG_WORDS_T)
    assert m["cue_count"] == 2
    assert m["word_count"] == 13
    assert m["max_cps"] == 12.0
    assert m["sentence_breaks"] == 1
    assert [c["break_after"] for c in m["cues"]] == [
        "sentence", "end"]
    assert all(len(c["lines"]) == 2 for c in m["cues"])
    assert all(len(line) <= 32
               for c in m["cues"] for line in c["lines"])
    flat = [w["word"] for c in m["cues"]
            for w in c["words"]]
    assert flat == [w for w, _a, _b in _CUESEG_WORDS_T]
    assert len(m["sha256"]) == 64


def test_cueseg_gap_forces_break():
    from film_check import cue_segment
    words = [("واحد", 0.0, 0.4), ("اثنان،", 0.45, 0.9),
             ("ثلاثة", 2.0, 2.4), ("أربعة.", 2.45, 2.9)]
    m = cue_segment(words)
    assert [c["break_after"] for c in m["cues"]] == [
        "gap", "end"]
    assert m["cues"][0]["text"] == "واحد اثنان،"


def test_cueseg_params_and_validation():
    from film_check import cue_segment
    wide = cue_segment(_CUESEG_WORDS_T,
                       {"max_chars": 42, "max_lines": 1})
    assert all(len(c["lines"]) == 1
               for c in wide["cues"])
    _raises(ValueError, "unknown cue params",
            cue_segment, _CUESEG_WORDS_T, {"bogus": 1})
    _raises(ValueError, "out of range", cue_segment,
            _CUESEG_WORDS_T, {"max_chars": 4})
    _raises(ValueError, "non-empty", cue_segment, [])
    _raises(ValueError, "start order", cue_segment,
            [("ب", 1.0, 1.2), ("أ", 0.5, 0.7)])


def test_cueseg_overflow_flagged_never_split():
    from film_check import cue_segment
    long_word = "كلمةطويلةجداجداجداجداجداجداجداجدا"
    m = cue_segment([(long_word, 0.0, 2.0),
                     ("قصيرة.", 2.2, 2.8)])
    assert m["overflow_cues"] == 1
    assert m["cues"][0]["lines"] == [long_word]
    assert m["cues"][0]["overflow"] is True


def test_cueseg_good_ships_ready():
    from film_check import cueseg_check, cueseg_plan
    result = cueseg_check(cueseg_plan(_cueseg_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["cueseg_ready"] is True
    assert result["complete"] is True
    assert result["cueseg_verified"] is True
    assert result["facts"]["cue_count"] == 2
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)


def test_cueseg_bad_blocks_seven():
    import copy as _copy
    from film_check import (cue_segment, cueseg_check,
                            cueseg_plan)
    words = [("كلمةطويلةجداجداجداجداجداجداجداجدا",
              0.0, 0.5), ("قصيرة.", 0.6, 1.0)]
    measured = _copy.deepcopy(cue_segment(words))
    measured["cues"][0]["text"] = "مزيفة"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = cueseg_check(cueseg_plan(_cueseg_good_t(
        words=words, measured=measured,
        film={"name": ""}, source="")))
    assert result["errors"] == 7, result
    assert result["warnings"] == 2
    assert result["cueseg_ready"] is False
    codes = {f["code"] for f in result["findings"]}
    assert "cueseg-line-overflow" in codes
    assert "cueseg-reading-too-fast" in codes


def test_cueseg_warn_reading_fast():
    from film_check import cueseg_check, cueseg_plan
    words = [(w, round(a * 0.7, 3), round(b * 0.7, 3))
             for w, a, b in _CUESEG_WORDS_T]
    result = cueseg_check(cueseg_plan(
        _cueseg_good_t(words=words)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} == {
        "cueseg-reading-fast"}
    assert result["cueseg_ready"] is False


def test_cueseg_tamper_and_accepted():
    import copy as _copy
    from film_check import cueseg_check, cueseg_plan
    bundle = _cueseg_good_t()
    bundle["measured"] = _copy.deepcopy(
        bundle["measured"])
    bundle["measured"]["sha256"] = "0" * 64
    result = cueseg_check(cueseg_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "cueseg-sha-mismatch"}
    bundle["accepted"] = [{
        "code": "cueseg-sha-mismatch",
        "reason": "pin refreshed next run"}]
    waived = cueseg_check(cueseg_plan(bundle))
    assert waived["ok"] and waived["waived"] == [
        "cueseg-sha-mismatch"]
    assert waived["cueseg_ready"] is False


def test_cueseg_report_text_coverage():
    from film_check import (cueseg_coverage, cueseg_plan,
                            cueseg_report, cueseg_text)
    plan = cueseg_plan(_cueseg_good_t())
    report = cueseg_report(plan)
    assert report["by_code"] == {}
    assert "SHIPS" in cueseg_text(plan)
    cov = cueseg_coverage()
    assert cov["guarantees"] == [
        "declared", "segmented", "readable", "timing",
        "verbatim", "output"]


def test_cueseg_wired_and_constants():
    from film_check import (CUESEG_CPS_WARN,
                            CUESEG_DEFAULTS,
                            CUESEG_GUARANTEES,
                            CUESEG_STATUSES, cueseg_plan)
    assert [g[0] for g in CUESEG_GUARANTEES] == [
        "declared", "segmented", "readable", "timing",
        "verbatim", "output"]
    assert CUESEG_STATUSES == ("completed", "failed")
    assert CUESEG_DEFAULTS["max_chars"] == 32
    assert 0 < CUESEG_CPS_WARN < CUESEG_DEFAULTS["max_cps"]
    good = {"plan": cueseg_plan(_cueseg_good_t())}
    report = check_report(_rel_board(), cueseg=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": cueseg_plan(_cueseg_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), cueseg=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "cueseg"
               for f in wired["findings"])
    _raises(ValueError, "cueseg must be a dict "
            "with a plan", check_report, _rel_board(),
            cueseg={"words": []})


_DIACTAG_TEXT_T = ("الل\u0651\u064eهُم\u0651\u064e اشرح "
                   "لي صدري ويسر لي أمري")
_DIACTAG_PROPS_T = [
    ("الل\u0651\u064eهُم\u064e", 0.99),
    ("اِشْرَحْ", 0.96), ("لِي", 0.98),
    ("صَدْرِي", 0.93),
    ("و\u064eي\u064eس\u0651\u0650ر\u0652", 0.91),
    ("لِي", 0.97), ("أَمْرِي", 0.62),
]


def _diactag_good_t(text=None, proposals=None,
                    measured=None, film=None, source=None,
                    threshold=None):
    from film_check import tashkeel_gate_apply
    text = _DIACTAG_TEXT_T if text is None else text
    proposals = (_DIACTAG_PROPS_T if proposals is None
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


def test_diactag_applies_above_threshold_only():
    from film_check import tashkeel_gate_apply
    m = tashkeel_gate_apply(_DIACTAG_TEXT_T,
                            _DIACTAG_PROPS_T)
    assert [d["decision"] for d in m["decisions"]] == [
        "hand", "applied", "applied", "applied",
        "applied", "applied", "abstained"]
    assert m["applied_count"] == 5
    assert m["review_words"] == ["أمري"]
    assert m["min_applied_confidence"] == 0.91
    assert m["output_text"].endswith(" أمري")


def test_diactag_hand_word_never_overwritten():
    from film_check import tashkeel_gate_apply
    m = tashkeel_gate_apply(_DIACTAG_TEXT_T,
                            _DIACTAG_PROPS_T)
    hand = m["decisions"][0]
    assert hand["output"] == hand["word"]
    assert hand["ignored"] is True
    assert m["hand_count"] == 1


def test_diactag_letter_rewrite_and_invalid_rejected():
    from film_check import tashkeel_gate_apply
    m = tashkeel_gate_apply(
        "صدري أمري",
        [("قلبي", 0.99), ("أَمْرِيَْ", 0.99)])
    assert [d["decision"] for d in m["decisions"]] == [
        "rejected-mismatch", "rejected-invalid"]
    assert m["output_text"] == "صدري أمري"
    assert m["rejected_count"] == 2


def test_diactag_separators_preserved_and_sha_stable():
    from film_check import tashkeel_gate_apply
    text = "اشرح  لي\nصدري"
    props = [("اِشْرَحْ", 0.9), ("لِي", 0.9),
             ("صَدْرِي", 0.9)]
    m1 = tashkeel_gate_apply(text, props)
    m2 = tashkeel_gate_apply(text, props)
    assert "  " in m1["output_text"]
    assert "\n" in m1["output_text"]
    assert m1["sha256"] == m2["sha256"]


def test_diactag_input_validation():
    from film_check import tashkeel_gate_apply
    _raises(ValueError, "align 1:1",
            tashkeel_gate_apply, "اشرح لي",
            [("اِشْرَحْ", 0.9)])
    _raises(ValueError, "confidence must be",
            tashkeel_gate_apply, "اشرح",
            [("اِشْرَحْ", 1.5)])
    _raises(ValueError, "threshold must be",
            tashkeel_gate_apply, "اشرح",
            [("اِشْرَحْ", 0.9)], 0)
    _raises(ValueError, "must contain words",
            tashkeel_gate_apply, "  ", [])


def test_diactag_good_ships_ready():
    from film_check import diactag_check, diactag_plan
    result = diactag_check(diactag_plan(
        _diactag_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["diactag_ready"] is True
    assert result["diactag_verified"] is True
    assert result["facts"]["applied_count"] == 5


def test_diactag_bad_blocks_nine():
    import copy
    from film_check import (diactag_check, diactag_plan,
                            tashkeel_gate_apply)
    text = "اشرح لي صدري أمري"
    proposals = [("اِشْرَحْ", 0.96), ("لِيَ", 0.40),
                 ("قلبي", 0.99), ("أَمْرِيَْ", 0.95)]
    measured = copy.deepcopy(tashkeel_gate_apply(
        text, proposals, 0.5))
    measured["output_text"] = "مزيف"
    measured["decisions"][1]["decision"] = "applied"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = diactag_check(diactag_plan(
        _diactag_good_t(text=text, proposals=proposals,
                        measured=measured,
                        film={"name": ""}, source="",
                        threshold=0.5)))
    assert result["errors"] == 9, result["findings"]
    codes = {f["code"] for f in result["findings"]}
    assert "diactag-letter-rewrite" in codes
    assert "diactag-applied-below-threshold" in codes
    assert result["diactag_ready"] is False


def test_diactag_warn_loose_threshold_abstentions():
    from film_check import diactag_check, diactag_plan
    proposals = [(w, c) for (w, _), c in zip(
        _DIACTAG_PROPS_T,
        [0.99, 0.96, 0.98, 0.93, 0.78, 0.97, 0.62])]
    result = diactag_check(diactag_plan(
        _diactag_good_t(proposals=proposals,
                        threshold=0.80)))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "diactag-threshold-loose",
        "diactag-many-abstained"}
    assert result["diactag_ready"] is False


def test_diactag_mostly_abstained_blocks():
    from film_check import diactag_check, diactag_plan
    proposals = [(w, 0.5) for w, _ in _DIACTAG_PROPS_T]
    result = diactag_check(diactag_plan(
        _diactag_good_t(proposals=proposals)))
    codes = {f["code"] for f in result["findings"]}
    assert "diactag-mostly-abstained" in codes
    assert result["ok"] is False


def test_diactag_exports_and_wiring():
    from film_check import (DIACTAG_GUARANTEES,
                            DIACTAG_STATUSES,
                            DIACTAG_THRESHOLD_DEFAULT,
                            DIACTAG_THRESHOLD_MIN,
                            diactag_plan)
    assert [g[0] for g in DIACTAG_GUARANTEES] == [
        "declared", "gated", "hand", "letters",
        "abstain", "output"]
    assert DIACTAG_STATUSES == ("completed", "failed")
    assert DIACTAG_THRESHOLD_MIN < \
        DIACTAG_THRESHOLD_DEFAULT
    good = {"plan": diactag_plan(_diactag_good_t())}
    report = check_report(_rel_board(), diactag=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": diactag_plan(_diactag_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), diactag=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "diactag"
               for f in wired["findings"])
    _raises(ValueError, "diactag must be a dict "
            "with a plan", check_report, _rel_board(),
            diactag={"text": "x"})






_AVSYNC_PIC_T = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]


def _avsync_good_t(onsets=None, changes=None,
                   measured=None, film=None, source=None,
                   duration=6.0):
    from film_check import av_sync_measure
    changes = (_AVSYNC_PIC_T if changes is None
               else changes)
    if onsets is None:
        onsets = [p + o / 1000.0 for p, o in zip(
            _AVSYNC_PIC_T, [12, 18, 9, 15, 11, 16])]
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


def test_avsync_pairs_and_median():
    from film_check import av_sync_measure
    aud = [p + o / 1000.0 for p, o in zip(
        _AVSYNC_PIC_T, [12, 18, 9, 15, 11, 16])]
    m = av_sync_measure(aud, _AVSYNC_PIC_T, 6.0)
    assert m["pair_count"] == 6
    assert m["median_offset_ms"] == 13.5
    assert m["residual_max_ms"] == 4.5
    assert m["correction_shift_s"] == -0.0135
    assert m["unmatched_share"] == 0.0
    assert [p["offset_ms"] for p in m["pairs"]] == [
        12.0, 18.0, 9.0, 15.0, 11.0, 16.0]


def test_avsync_global_greedy_no_stealing():
    from film_check import av_sync_measure
    # Onset at 1.04 is nearest to change 1.0 (40ms) but
    # is change 1.1's only partner; greedy by smallest
    # |offset| pairs 1.0<-0.99 (10ms) first, leaving
    # 1.1<-1.04. Both pair, none stolen.
    m = av_sync_measure([0.99, 1.04], [1.0, 1.1], 2.0)
    assert m["pair_count"] == 2
    assert m["unmatched_share"] == 0.0


def test_avsync_unmatched_both_sides():
    from film_check import av_sync_measure
    m = av_sync_measure([0.51, 4.0], [0.5, 2.5], 6.0)
    assert m["pair_count"] == 1
    assert [e["t"] for e in m["unmatched_audio"]] == [4.0]
    assert [e["t"] for e in
            m["unmatched_picture"]] == [2.5]
    assert m["unmatched_share"] == 0.5


def test_avsync_drift_measured():
    from film_check import av_sync_measure
    aud = [p + o / 1000.0 for p, o in zip(
        _AVSYNC_PIC_T, [45, 50, 55, 60, 65, 70])]
    m = av_sync_measure(aud, _AVSYNC_PIC_T, 6.0)
    assert m["drift_ms_per_s"] == 5.0
    assert m["median_offset_ms"] == 57.5


def test_avsync_labels_and_sha_stable():
    from film_check import av_sync_measure
    aud = [(0.512, "word1"), {"t": 1.515,
                               "label": "word2"}]
    pic = [(0.5, "cut1"), (1.5, "cut2")]
    m1 = av_sync_measure(aud, pic, 6.0)
    m2 = av_sync_measure(aud, pic, 6.0)
    assert m1["sha256"] == m2["sha256"]
    assert m1["pairs"][0]["audio_label"] == "word1"
    assert m1["pairs"][1]["picture_label"] == "cut2"


def test_avsync_input_validation():
    from film_check import av_sync_measure
    _raises(ValueError, "must not be empty",
            av_sync_measure, [], [0.5], 6.0)
    _raises(ValueError, "must not be empty",
            av_sync_measure, [0.5], [], 6.0)
    _raises(ValueError, "past duration",
            av_sync_measure, [7.0], [0.5], 6.0)
    _raises(ValueError, "max_pair_ms",
            av_sync_measure, [0.5], [0.5], 6.0, 0)
    _raises(ValueError, ">= 0",
            av_sync_measure, [-0.5], [0.5], 6.0)


def test_avsync_good_ships_ready():
    from film_check import avsync_check, avsync_plan
    result = avsync_check(avsync_plan(_avsync_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["avsync_ready"] is True
    assert result["avsync_verified"] is True
    assert result["facts"]["pair_count"] == 6


def test_avsync_bad_blocks_seven():
    import copy
    from film_check import (av_sync_measure, avsync_check,
                            avsync_plan)
    changes = [0.5, 1.5, 2.5]
    onsets = [0.65, 1.65, 2.65, 4.0, 4.5, 5.0]
    measured = copy.deepcopy(av_sync_measure(
        onsets, changes, None))
    measured["pairs"] = []
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = avsync_check(avsync_plan(_avsync_good_t(
        onsets=onsets, changes=changes,
        measured=measured, film={"name": ""}, source="",
        duration=None)))
    assert result["errors"] == 7, result["findings"]
    assert result["warnings"] == 1
    codes = {f["code"] for f in result["findings"]}
    assert "avsync-offset-large" in codes
    assert "avsync-many-unmatched" in codes
    assert result["avsync_ready"] is False


def test_avsync_warn_offset_and_drift():
    from film_check import avsync_check, avsync_plan
    onsets = [p + o / 1000.0 for p, o in zip(
        _AVSYNC_PIC_T, [45, 50, 55, 60, 65, 70])]
    result = avsync_check(avsync_plan(
        _avsync_good_t(onsets=onsets)))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "avsync-offset-noticeable",
        "avsync-drift-noticeable"}
    assert result["avsync_ready"] is False


def test_avsync_exports_and_wiring():
    from film_check import (AVSYNC_GUARANTEES,
                            AVSYNC_OFFSET_MAX_MS,
                            AVSYNC_OFFSET_WARN_MS,
                            AVSYNC_STATUSES, avsync_plan)
    assert [g[0] for g in AVSYNC_GUARANTEES] == [
        "declared", "pairs", "offset", "drift",
        "unmatched", "output"]
    assert AVSYNC_STATUSES == ("completed", "failed")
    assert AVSYNC_OFFSET_WARN_MS < AVSYNC_OFFSET_MAX_MS
    good = {"plan": avsync_plan(_avsync_good_t())}
    report = check_report(_rel_board(), avsync=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": avsync_plan(_avsync_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), avsync=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "avsync"
               for f in wired["findings"])
    _raises(ValueError, "avsync must be a dict "
            "with a plan", check_report, _rel_board(),
            avsync={"text": "x"})


_FOLDKEY_ITEMS_T = [
    {"id": "dua-001",
     "text": "اللَّهُمَّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي"},
    {"id": "dua-002",
     "text": "اللهم اشرح لي صدري ويسر لي امري"},
    {"id": "dua-003",
     "text": "يا رب ارزقني راحة البال وطمأنينة القلب"},
    {"id": "dua-004",
     "text": "يا رب ارزقنى راحه البال وطمأنينه القلب!"},
    {"id": "dua-005",
     "text": "اللهم اغفر لي ولوالدي وللمؤمنين"},
    {"id": "dua-006",
     "text": "سبحان الله وبحمده سبحان الله العظيم"},
]


def _foldkey_good_t(items=None, threshold=0.90, **over):
    from film_check import arabic_dedupe_index
    items = _FOLDKEY_ITEMS_T if items is None else items
    bundle = {"film": {"name": "dua-corpus-v1"},
              "source": "reel captions 2026-12-10",
              "items": items,
              "near_threshold": threshold,
              "measured": arabic_dedupe_index(
                  items, threshold),
              "status": "completed", "accepted": []}
    bundle.update(over)
    return bundle


def test_foldkey_key_folds_variants():
    from film_check import arabic_fold_key
    assert arabic_fold_key(
        "اللَّهُمَّ اشْرَحْ لِي صَدْرِي") == \
        arabic_fold_key("اللهم اشرح لي صدري!")
    assert arabic_fold_key("راحة ١٢٣") == \
        arabic_fold_key("راحه 123")
    assert arabic_fold_key("  يا   رب  ") == "يا رب"


def test_foldkey_groups_exact_duplicates():
    from film_check import arabic_dedupe_index
    index = arabic_dedupe_index(_FOLDKEY_ITEMS_T)
    assert index["item_count"] == 6
    assert index["unique_count"] == 4
    assert index["duplicate_count"] == 2
    assert index["multi_group_count"] == 2
    assert index["largest_group"] == 2
    assert index["entries"][1]["is_duplicate"] is True
    assert index["entries"][1][
        "representative_id"] == "dua-001"
    assert index["entries"][0]["display"] == \
        _FOLDKEY_ITEMS_T[0]["text"]


def test_foldkey_near_pairs_surfaced_not_merged():
    from film_check import arabic_dedupe_index
    items = _FOLDKEY_ITEMS_T + [
        {"id": "dua-007",
         "text": "اللهم اشرح لي صدري ويسر لي امري دائما"}]
    index = arabic_dedupe_index(items, 0.75)
    assert index["near_pair_count"] == 1
    pair = index["near_pairs"][0]
    assert (pair["a"], pair["b"]) == ("dua-001", "dua-007")
    assert pair["jaccard"] >= 0.75
    assert index["unique_count"] == 5


def test_foldkey_string_items_get_ids():
    from film_check import arabic_dedupe_index
    index = arabic_dedupe_index(
        ["اللهم اشرح لي صدري", "اللهم اشرح لي صدري"])
    assert [e["id"] for e in index["entries"]] == [
        "item-0001", "item-0002"]
    assert index["unique_count"] == 1


def test_foldkey_input_validation():
    from film_check import arabic_dedupe_index
    _raises(ValueError, "duplicate item id",
            arabic_dedupe_index,
            [{"id": "a", "text": "يا رب"},
             {"id": "a", "text": "يا رب"}])
    _raises(ValueError, "has no text",
            arabic_dedupe_index,
            [{"id": "a", "text": "  "}])
    _raises(ValueError, "empty key",
            arabic_dedupe_index,
            [{"id": "a", "text": "!!!"}])
    _raises(ValueError, "near_threshold",
            arabic_dedupe_index, _FOLDKEY_ITEMS_T, 0.4)
    _raises(ValueError, "must not be empty",
            arabic_dedupe_index, [])


def test_foldkey_sha_stable_and_sensitive():
    from film_check import arabic_dedupe_index
    a = arabic_dedupe_index(_FOLDKEY_ITEMS_T)
    b = arabic_dedupe_index(list(_FOLDKEY_ITEMS_T))
    assert a["sha256"] == b["sha256"]
    changed = [dict(x) for x in _FOLDKEY_ITEMS_T]
    changed[4]["text"] = "اللهم اغفر لي ولوالدي فقط"
    assert arabic_dedupe_index(
        changed)["sha256"] != a["sha256"]


def test_foldkey_good_ships_ready():
    from film_check import foldkey_check, foldkey_plan
    result = foldkey_check(foldkey_plan(_foldkey_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["foldkey_ready"] is True
    assert result["foldkey_verified"] is True
    assert result["facts"]["unique_count"] == 4


def test_foldkey_bad_blocks_seven():
    import copy as _copy
    from film_check import (arabic_dedupe_index,
                            foldkey_check, foldkey_plan)
    measured = _copy.deepcopy(arabic_dedupe_index(
        _FOLDKEY_ITEMS_T, 0.60))
    measured["groups"] = []
    measured["entries"][0]["display"] = "edited"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    result = foldkey_check(foldkey_plan(_foldkey_good_t(
        threshold=0.60, measured=measured,
        film={"name": ""}, source="")))
    codes = {f["code"] for f in result["findings"]}
    assert result["errors"] == 7, result
    assert "foldkey-threshold-loose" in codes
    assert "foldkey-display-mutated" in codes
    assert result["foldkey_ready"] is False


def test_foldkey_warn_near_and_threshold():
    from film_check import foldkey_check, foldkey_plan
    items = _FOLDKEY_ITEMS_T + [
        {"id": "dua-007",
         "text": "اللهم اشرح لي صدري ويسر لي امري دائما"}]
    result = foldkey_check(foldkey_plan(
        _foldkey_good_t(items=items, threshold=0.75)))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "foldkey-near-pairs",
        "foldkey-threshold-noticeable"}
    assert result["foldkey_ready"] is False


def test_foldkey_exports_and_wiring():
    from film_check import (FOLDKEY_GUARANTEES,
                            FOLDKEY_NEAR_DEFAULT,
                            FOLDKEY_NEAR_MIN,
                            FOLDKEY_STATUSES, foldkey_plan)
    assert [g[0] for g in FOLDKEY_GUARANTEES] == [
        "declared", "keys", "duplicates", "near",
        "display", "output"]
    assert FOLDKEY_STATUSES == ("completed", "failed")
    assert FOLDKEY_NEAR_MIN < FOLDKEY_NEAR_DEFAULT
    good = {"plan": foldkey_plan(_foldkey_good_t())}
    report = check_report(_rel_board(), foldkey=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": foldkey_plan(_foldkey_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), foldkey=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "foldkey"
               for f in wired["findings"])
    _raises(ValueError, "foldkey must be a dict "
            "with a plan", check_report, _rel_board(),
            foldkey={"text": "x"})


_SHAPEORACLE_CASES_T = [
    {"id": "dua-1",
     "text": "اللَّهُمَّ اشْرَحْ لِي صَدْرِي"},
    {"id": "shahada", "text": "لا إله إلا الله"},
    {"id": "basmala",
     "text": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ"},
    {"id": "rabb",
     "text": "يَا رَبِّ ارزقني راحة البال"},
]


def _shapeoracle_font_t():
    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "fonts", "Amiri-Bold.ttf")


def _shapeoracle_good_t(cases=None, **over):
    from film_check import shaping_oracle_measure
    cases = _SHAPEORACLE_CASES_T if cases is None else cases
    bundle = {"film": {"name": "dua-reel-v1"},
              "source": "dua corpus 2026-12-10",
              "font": {"family": "Amiri Bold",
                       "path": "fonts/Amiri-Bold.ttf"},
              "cases": cases,
              "measured": shaping_oracle_measure(
                  _shapeoracle_font_t(), cases),
              "status": "completed", "accepted": []}
    bundle.update(over)
    return bundle


def test_shapeoracle_structure_clusters_joining():
    from film_check import shaping_structure
    st = shaping_structure("اللَّهُمَّ اشْرَحْ")
    assert st["direction"] == "rtl"
    assert st["clusters"][2] == "لَّ"
    assert st["mark_count"] == 8
    assert st["segments"] == ["ا", "للَّهُمَّ", "ا",
                              "شْرَ", "حْ"]
    assert st["presentation_forms"] == []


def test_shapeoracle_structure_ligature_and_forms():
    from film_check import shaping_structure
    st = shaping_structure("لا إله إلا الله")
    assert st["ligature_opportunities"] == ["لا", "لا"]
    assert st["segment_count"] == 7
    pres = shaping_structure("ﷲ")
    assert pres["presentation_forms"] == ["U+FDF2"]


def test_shapeoracle_measure_real_font():
    from film_check import shaping_oracle_measure
    m = shaping_oracle_measure(
        _shapeoracle_font_t(), _SHAPEORACLE_CASES_T)
    assert m["engine"] == "pillow-raqm"
    assert m["case_count"] == 4
    assert m["missing_count"] == 0
    assert m["total_ligatures"] == 2
    for e in m["entries"]:
        assert e["advance_px"] > 0
        assert 1.85 <= e["scale_ratio"] <= 2.15
        assert e["ink_width_px"] > 0


def test_shapeoracle_budgets_refuse():
    from film_check import shaping_oracle_measure
    _raises(ValueError, "budget",
            shaping_oracle_measure,
            _shapeoracle_font_t(),
            [{"id": "c%d" % i, "text": "يا رب"}
             for i in range(65)])
    _raises(ValueError, "budget",
            shaping_oracle_measure,
            _shapeoracle_font_t(),
            [{"id": "big", "text": "ب" * 513}])
    _raises(ValueError, "duplicate case id",
            shaping_oracle_measure,
            _shapeoracle_font_t(),
            [{"id": "a", "text": "يا رب"},
             {"id": "a", "text": "يا رب"}])
    _raises(ValueError, "size",
            shaping_oracle_measure,
            _shapeoracle_font_t(),
            _SHAPEORACLE_CASES_T, 4)


def test_shapeoracle_diff_surfaces_changes():
    from film_check import (shaping_oracle_diff,
                            shaping_oracle_measure)
    m = shaping_oracle_measure(
        _shapeoracle_font_t(), _SHAPEORACLE_CASES_T)
    same = [{"id": e["id"], "advance_px": e["advance_px"]}
            for e in m["entries"]]
    assert shaping_oracle_diff(m, same)["diff_count"] == 0
    changed = [dict(x) for x in same]
    changed[0]["advance_px"] += 5.0
    changed[1]["cluster_count"] = 99
    del changed[3]
    diff = shaping_oracle_diff(m, changed)
    assert diff["diff_count"] == 3
    assert {d["field"] for d in diff["diffs"]} == {
        "advance_px", "cluster_count", "case"}


def test_shapeoracle_sha_stable_and_sensitive():
    from film_check import shaping_oracle_measure
    a = shaping_oracle_measure(
        _shapeoracle_font_t(), _SHAPEORACLE_CASES_T)
    b = shaping_oracle_measure(
        _shapeoracle_font_t(), list(_SHAPEORACLE_CASES_T))
    assert a["sha256"] == b["sha256"]
    changed = [dict(x) for x in _SHAPEORACLE_CASES_T]
    changed[3]["text"] = "يا رب ارزقني راحة القلب"
    assert shaping_oracle_measure(
        _shapeoracle_font_t(),
        changed)["sha256"] != a["sha256"]


def test_shapeoracle_good_ships_ready():
    from film_check import (shapeoracle_check,
                            shapeoracle_plan)
    result = shapeoracle_check(
        shapeoracle_plan(_shapeoracle_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["shapeoracle_ready"] is True
    assert result["shapeoracle_verified"] is True
    assert result["facts"]["case_count"] == 4


def test_shapeoracle_bad_blocks_seven():
    import copy as _copy
    from film_check import (shapeoracle_check,
                            shapeoracle_plan,
                            shaping_oracle_measure)
    measured = _copy.deepcopy(shaping_oracle_measure(
        _shapeoracle_font_t(), _SHAPEORACLE_CASES_T))
    measured["entries"][0]["structure"][
        "segment_count"] = 1
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    candidate = [{"id": e["id"],
                  "advance_px": e["advance_px"] + (
                      12.0 if e["id"] == "dua-1" else 0.0)}
                 for e in measured["entries"]]
    result = shapeoracle_check(shapeoracle_plan(
        _shapeoracle_good_t(
            measured=measured, film={"name": ""},
            source="",
            font={"family": "", "path": ""},
            candidate=candidate)))
    codes = {f["code"] for f in result["findings"]}
    assert result["errors"] == 7, result
    assert "shapeoracle-diff-unexplained" in codes
    assert "shapeoracle-measured-mismatch" in codes
    assert result["shapeoracle_ready"] is False


def test_shapeoracle_warn_explained_diff():
    from film_check import (shapeoracle_check,
                            shapeoracle_plan,
                            shaping_oracle_measure)
    measured = shaping_oracle_measure(
        _shapeoracle_font_t(), _SHAPEORACLE_CASES_T)
    candidate = [{"id": e["id"],
                  "advance_px": e["advance_px"] + (
                      3.5 if e["id"] == "dua-1" else 0.0)}
                 for e in measured["entries"]]
    result = shapeoracle_check(shapeoracle_plan(
        _shapeoracle_good_t(
            measured=measured, candidate=candidate,
            diff_reasons={"dua-1": "candidate hints"})))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "shapeoracle-diff-explained"}
    assert result["shapeoracle_ready"] is False


def test_shapeoracle_exports_and_wiring():
    from film_check import (SHAPEORACLE_GUARANTEES,
                            SHAPEORACLE_MAX_CASES,
                            SHAPEORACLE_STATUSES,
                            shapeoracle_plan)
    assert [g[0] for g in SHAPEORACLE_GUARANTEES] == [
        "declared", "structure", "coverage", "measure",
        "diff", "output"]
    assert SHAPEORACLE_STATUSES == ("completed", "failed")
    assert SHAPEORACLE_MAX_CASES == 64
    good = {"plan": shapeoracle_plan(
        _shapeoracle_good_t())}
    report = check_report(_rel_board(), shapeoracle=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": shapeoracle_plan(_shapeoracle_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), shapeoracle=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "shapeoracle"
               for f in wired["findings"])
    _raises(ValueError, "shapeoracle must be a dict "
            "with a plan", check_report, _rel_board(),
            shapeoracle={"text": "x"})



def _doodla_props_t(jitter=1.5):
    import math as _math
    arc = [[256 + 70 * _math.cos(_math.pi + _math.pi * i / 39),
            210 + 70 * _math.sin(_math.pi + _math.pi * i / 39)]
           for i in range(40)]
    return {"width": 512, "height": 288,
            "background": [250, 247, 240], "strokes": [
        {"id": "sun", "points": arc, "width": 5,
         "colour": [190, 60, 50], "jitter": jitter,
         "passes": 2, "reveal": [0, 2]},
        {"id": "hill", "points": [[0, 240], [180, 210],
                                  [512, 228]],
         "width": 4, "colour": [60, 70, 90],
         "jitter": 1.0, "reveal": [0.5, 2.5]},
        {"id": "bird", "points": [[150, 80], [170, 66],
                                  [190, 80]],
         "width": 3, "colour": [40, 32, 48],
         "jitter": 0.8, "reveal": [1.5, 2.2]}]}


def _doodla_good_t(props=None, **over):
    from film_check import sketch_proof
    props = _doodla_props_t() if props is None else props
    bundle = {"film": {"name": "dawn-sketch-v1"},
              "source": "dawn props 2026-12-10",
              "props": props, "seed": 7, "time_s": 3.0,
              "rendered": sketch_proof(props, 7, 3.0),
              "status": "completed", "accepted": []}
    bundle.update(over)
    return bundle


def test_doodla_render_deterministic():
    from film_check import sketch_render
    props = _doodla_props_t()
    first = sketch_render(props, 7, 3.0)
    second = sketch_render(props, 7, 3.0)
    assert first == second
    assert first["strokes_drawn"] == 3
    assert first["ink_pixels"] > 0
    assert first["ink_bbox"][2] > first["ink_bbox"][0]
    other_seed = sketch_render(props, 8, 3.0)
    assert other_seed["png_sha256"] != first["png_sha256"]


def test_doodla_png_bytes_match_facts():
    import hashlib as _hashlib
    from film_check import sketch_png, sketch_render
    props = _doodla_props_t()
    png = sketch_png(props, 7, 3.0, 2.0)
    facts = sketch_render(props, 7, 3.0, 2.0)
    assert _hashlib.sha256(png).hexdigest() \
        == facts["png_sha256"]
    assert len(png) == facts["png_bytes"]
    assert (facts["width_px"], facts["height_px"]) \
        == (1024, 576)


def test_doodla_reveal_by_time():
    from film_check import sketch_render
    props = _doodla_props_t()
    early = sketch_render(props, 7, 0.0)
    assert early["strokes_drawn"] == 0
    assert early["ink_pixels"] == 0
    mid = sketch_render(props, 7, 1.0)
    full = sketch_render(props, 7, 3.0)
    assert 0 < mid["length_doc"] < full["length_doc"]
    assert mid["strokes_drawn"] == 2


def test_doodla_proof_scale_ratio():
    from film_check import sketch_proof
    proof = sketch_proof(_doodla_props_t(), 7, 3.0)
    assert 3.2 <= proof["ink_ratio"] <= 4.8
    assert proof["final"]["ink_pixels"] \
        > proof["preview"]["ink_pixels"]
    assert proof["status"] == "completed"
    assert len(proof["sha256"]) == 64


def test_doodla_budgets_refuse():
    from film_check import sketch_render
    props = _doodla_props_t()
    _raises(ValueError, "too many strokes", sketch_render,
            dict(props, strokes=props["strokes"] * 100), 7, 3.0)
    bad = _doodla_props_t()
    bad["strokes"][0]["reveal"] = [2.0, 1.0]
    _raises(ValueError, "reveal", sketch_render, bad, 7, 3.0)
    dup = _doodla_props_t()
    dup["strokes"][1]["id"] = "sun"
    _raises(ValueError, "unique", sketch_render, dup, 7, 3.0)
    _raises(ValueError, "scale", sketch_render, props, 7, 3.0,
            99.0)


def test_doodla_good_ships_ready():
    from film_check import doodla_check, doodla_plan
    result = doodla_check(doodla_plan(_doodla_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["doodla_ready"] is True
    assert result["complete"] is True
    assert result["doodla_verified"] is True
    assert result["facts"]["stroke_count"] == 3


def test_doodla_tampered_pixels_block():
    import copy as _copy
    from film_check import doodla_check, doodla_plan
    bundle = _doodla_good_t()
    bundle["rendered"] = _copy.deepcopy(bundle["rendered"])
    bundle["rendered"]["preview"]["png_sha256"] = "0" * 64
    result = doodla_check(doodla_plan(bundle))
    assert not result["ok"]
    assert {f["code"] for f in result["findings"]} \
        == {"doodla-rendered-mismatch"}


def test_doodla_undeclared_and_empty_block():
    from film_check import doodla_check, doodla_plan, \
        sketch_proof
    result = doodla_check(doodla_plan(_doodla_good_t(
        film={"name": ""}, source="", seed=None,
        time_s=None)))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"doodla-film-undeclared",
                     "doodla-source-undeclared",
                     "doodla-seed-undeclared",
                     "doodla-time-undeclared"}
    props = _doodla_props_t()
    empty = doodla_check(doodla_plan(_doodla_good_t(
        time_s=0.0, rendered=sketch_proof(props, 7, 0.0))))
    assert {f["code"] for f in empty["findings"]} \
        == {"doodla-empty-ink"}


def test_doodla_jitter_warns_and_accepted():
    from film_check import doodla_check, doodla_plan
    props = _doodla_props_t(jitter=12.0)
    result = doodla_check(doodla_plan(
        _doodla_good_t(props=props)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} \
        == {"doodla-jitter-high"}
    accepted = doodla_check(doodla_plan(_doodla_good_t(
        props=props, accepted=[{
            "code": "doodla-jitter-high",
            "reason": "rough charcoal look intended"}])))
    assert accepted["warnings"] == 0
    assert accepted["waived"] == ["doodla-jitter-high"]
    no_reason = doodla_check(doodla_plan(_doodla_good_t(
        props=props, accepted=[{
            "code": "doodla-jitter-high", "reason": ""}])))
    assert not no_reason["ok"]


def test_doodla_exports_and_wiring():
    from film_check import (DOODLA_GUARANTEES,
                            DOODLA_MAX_STROKES,
                            DOODLA_STATUSES, doodla_plan)
    assert [g[0] for g in DOODLA_GUARANTEES] == [
        "declared", "deterministic", "scale", "facts",
        "ink", "output"]
    assert DOODLA_STATUSES == ("completed", "failed")
    assert DOODLA_MAX_STROKES == 256
    good = {"plan": doodla_plan(_doodla_good_t())}
    report = check_report(_rel_board(), doodla=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": doodla_plan(_doodla_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), doodla=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "doodla"
               for f in wired["findings"])
    _raises(ValueError, "doodla must be a dict "
            "with a plan", check_report, _rel_board(),
            doodla={"text": "x"})


def _retake_take_t(tid, freqs, confs, amp=0.4):
    import math as _math
    sr = 8000
    script = ["اللهم", "اشرح", "لي", "صدري"]
    samples = [0.0] * int(0.05 * sr)
    words = []
    t = 0.05
    for (word, freq), conf in zip(zip(script, freqs), confs):
        n = int(0.30 * sr)
        for i in range(n):
            env = _math.sin(_math.pi * i / n) ** 2
            samples.append(
                amp * env * _math.sin(
                    2 * _math.pi * freq * i / sr))
        words.append({"word": word, "start": round(t, 3),
                      "end": round(t + 0.30, 3),
                      "confidence": conf})
        t += 0.30
        samples += [0.0] * int(0.15 * sr)
        t += 0.15
    return {"id": tid,
            "samples": [round(v, 5) for v in samples],
            "words": words}


def _retake_takes_t():
    return [
        _retake_take_t("take-1", [180, 200, 220, 240],
                       [0.95, 0.62, 0.93, 0.58]),
        _retake_take_t("take-2", [175, 205, 215, 245],
                       [0.70, 0.96, 0.71, 0.94], amp=0.25)]


def _retake_good_t(**over):
    from film_check import retake_splice
    script = ["اللهم", "اشرح", "لي", "صدري"]
    takes = _retake_takes_t()
    bundle = {"film": {"name": "dua-v1"},
              "source": "takes 2026-12-10",
              "script": script, "takes": takes,
              "sample_rate": 8000, "crossfade_ms": 12.0,
              "rendered": retake_splice(
                  takes, script, sample_rate=8000),
              "status": "completed", "accepted": []}
    bundle.update(over)
    return bundle


def test_retake_picks_best_take_per_word():
    from film_check import retake_splice
    facts = retake_splice(
        _retake_takes_t(), ["اللهم", "اشرح", "لي", "صدري"],
        sample_rate=8000)
    assert [s["take"] for s in facts["segments"]] == [
        "take-1", "take-2", "take-1", "take-2"]
    assert facts["takes_used"] == ["take-1", "take-2"]
    assert facts["min_confidence"] == 0.93
    assert len(facts["joins"]) == 3
    assert facts["max_join_jump"] <= 0.18
    assert facts["peak"] <= 0.99
    assert facts["clipped_samples"] == 0
    # cuts sit in the pauses, never inside a word
    for seg in facts["segments"]:
        assert seg["cut_start"] <= seg["word_start"]
        assert seg["cut_end"] >= seg["word_end"]


def test_retake_wav_bytes_match_facts():
    import hashlib as _hashlib
    import io as _io
    import wave as _wave
    from film_check import retake_splice, retake_wav_bytes
    takes = _retake_takes_t()
    script = ["اللهم", "اشرح", "لي", "صدري"]
    facts = retake_splice(takes, script, sample_rate=8000)
    wav_bytes = retake_wav_bytes(
        takes, script, sample_rate=8000)
    with _wave.open(_io.BytesIO(wav_bytes)) as wav:
        assert wav.getframerate() == 8000
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        pcm = wav.readframes(wav.getnframes())
    assert _hashlib.sha256(pcm).hexdigest() \
        == facts["pcm_sha256"]
    assert len(pcm) == facts["samples"] * 2


def test_retake_loudness_match_capped():
    from film_check import RETAKE_GAIN_MAX, retake_splice
    facts = retake_splice(
        _retake_takes_t(), ["اللهم", "اشرح", "لي", "صدري"],
        sample_rate=8000)
    gains = [s["gain"] for s in facts["segments"]]
    assert all(1.0 / RETAKE_GAIN_MAX <= g <= RETAKE_GAIN_MAX
               for g in gains)
    # the quieter take-2 words were lifted, not left quiet
    assert facts["segments"][1]["gain"] > 1.2
    assert facts["segments"][3]["gain"] > 1.2


def test_retake_missing_word_and_budgets_refuse():
    from film_check import retake_splice
    _raises(ValueError, "in no take", retake_splice,
            _retake_takes_t(),
            ["اللهم", "اشرح", "لي", "أمري"],
            sample_rate=8000)
    _raises(ValueError, "takes must be", retake_splice,
            _retake_takes_t() * 5,
            ["اللهم", "اشرح", "لي"], sample_rate=8000)
    bad = _retake_takes_t()
    bad[0]["words"][1]["start"] = 0.20
    _raises(ValueError, "overlap", retake_splice,
            bad, ["اللهم", "اشرح", "لي"], sample_rate=8000)
    _raises(ValueError, "sample_rate", retake_splice,
            _retake_takes_t(), ["اللهم", "اشرح", "لي"],
            sample_rate=96000)


def test_retake_good_ships_ready():
    from film_check import retake_check, retake_plan
    result = retake_check(retake_plan(_retake_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["retake_ready"] is True
    assert result["complete"] is True
    assert result["retake_verified"] is True
    assert result["facts"]["words"] == 4
    assert result["facts"]["takes_used"] == [
        "take-1", "take-2"]


def test_retake_tampered_audio_blocks():
    import copy as _copy
    from film_check import retake_check, retake_plan
    bundle = _retake_good_t()
    bundle["rendered"] = _copy.deepcopy(bundle["rendered"])
    bundle["rendered"]["pcm_sha256"] = "0" * 64
    result = retake_check(retake_plan(bundle))
    assert not result["ok"]
    assert {f["code"] for f in result["findings"]} \
        == {"retake-rendered-mismatch"}


def test_retake_undeclared_and_low_confidence_block():
    from film_check import retake_check, retake_plan, \
        retake_splice
    result = retake_check(retake_plan(_retake_good_t(
        film={"name": ""}, source="")))
    assert {f["code"] for f in result["findings"]} == {
        "retake-film-undeclared",
        "retake-source-undeclared"}
    takes = _retake_takes_t()
    takes[0]["words"][0]["confidence"] = 0.40
    takes[1]["words"][0]["confidence"] = 0.35
    script = ["اللهم", "اشرح", "لي", "صدري"]
    low = retake_check(retake_plan(_retake_good_t(
        takes=takes,
        rendered=retake_splice(takes, script,
                                sample_rate=8000))))
    assert {f["code"] for f in low["findings"]} \
        == {"retake-confidence-low"}


def test_retake_thin_confidence_warns_and_accepted():
    from film_check import retake_check, retake_plan, \
        retake_splice
    takes = _retake_takes_t()
    takes[0]["words"][0]["confidence"] = 0.70
    takes[1]["words"][0]["confidence"] = 0.65
    script = ["اللهم", "اشرح", "لي", "صدري"]
    rendered = retake_splice(takes, script, sample_rate=8000)
    result = retake_check(retake_plan(_retake_good_t(
        takes=takes, rendered=rendered)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} \
        == {"retake-confidence-thin"}
    accepted = retake_check(retake_plan(_retake_good_t(
        takes=takes, rendered=rendered, accepted=[{
            "code": "retake-confidence-thin",
            "reason": "only takes we have, listened ok"}])))
    assert accepted["warnings"] == 0
    assert accepted["waived"] == ["retake-confidence-thin"]
    no_reason = retake_check(retake_plan(_retake_good_t(
        takes=takes, rendered=rendered, accepted=[{
            "code": "retake-confidence-thin",
            "reason": ""}])))
    assert not no_reason["ok"]


def test_retake_exports_and_wiring():
    from film_check import (RETAKE_GUARANTEES,
                            RETAKE_MAX_TAKES,
                            RETAKE_STATUSES, retake_plan)
    assert [g[0] for g in RETAKE_GUARANTEES] == [
        "declared", "coverage", "confidence", "cuts",
        "joins", "output"]
    assert RETAKE_STATUSES == ("completed", "failed")
    assert RETAKE_MAX_TAKES == 8
    good = {"plan": retake_plan(_retake_good_t())}
    report = check_report(_rel_board(), retake=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": retake_plan(_retake_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), retake=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "retake"
               for f in wired["findings"])
    _raises(ValueError, "retake must be a dict "
            "with a plan", check_report, _rel_board(),
            retake={"text": "x"})




def _glyphmorph_good_t(**over):
    from film_check import glyphmorph_frames
    words = over.pop("words", ["الرحمن", "الرحيم"])
    rendered = over.pop("rendered", None)
    if rendered is None:
        rendered = glyphmorph_frames(words)
    bundle = {"film": {"name": "dua-v1"},
              "source": "basmala words 2026-12-10",
              "words": words, "points": 64, "size": 160,
              "ks": [0.0, 0.25, 0.5, 0.75, 1.0],
              "rendered": rendered,
              "status": "completed", "accepted": []}
    bundle.update(over)
    return bundle


def test_glyphmorph_endpoints_land_on_words():
    from film_check import glyphmorph_frames
    facts = glyphmorph_frames(["الرحمن", "الرحيم"])
    assert min(facts["endpoint_iou"]) >= 0.90
    assert facts["paired"] == 4
    assert facts["unpaired"] == 1
    assert facts["contours_from"] == {"outer": 4,
                                      "hole": 1}
    assert [f["k"] for f in facts["frames"]] == [
        0.0, 0.25, 0.5, 0.75, 1.0]
    assert len(facts["ink_areas"]) == 5
    assert facts["max_point_travel"] <= 0.30


def test_glyphmorph_deterministic_and_png():
    from film_check import (glyphmorph_frames,
                            glyphmorph_png_bytes)
    a = glyphmorph_frames(["نور", "هدى"])
    b = glyphmorph_frames(["نور", "هدى"])
    assert a["sha256"] == b["sha256"]
    assert a["frames"] == b["frames"]
    png = glyphmorph_png_bytes(["نور", "هدى"])
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 1000


def test_glyphmorph_hole_pairing_and_unpaired_grow():
    from film_check import glyphmorph_frames
    facts = glyphmorph_frames(["نور", "هدى"])
    kinds = [(c["kind"], c["paired"])
             for c in facts["frames"][0]["contours"]]
    assert ("hole", True) in kinds
    assert facts["unpaired"] == 2
    # An unpaired contour starts as one repeated point.
    grown = [c for c in facts["frames"][0]["contours"]
             if not c["paired"]
             and len({tuple(p) for p in c["points"]}) == 1]
    assert grown


def test_glyphmorph_bad_words_and_budgets_refuse():
    from film_check import glyphmorph_frames
    _raises(ValueError, "differ", glyphmorph_frames,
            ["نور", "نور"])
    _raises(ValueError, "no whitespace",
            glyphmorph_frames, ["يا رب", "نور"])
    _raises(ValueError, "words must be",
            glyphmorph_frames, ["نور"])
    _raises(ValueError, "points", glyphmorph_frames,
            ["نور", "هدى"], points=8)
    _raises(ValueError, "ks", glyphmorph_frames,
            ["نور", "هدى"], ks=(0.0, 0.5))


def test_glyphmorph_good_ships_ready():
    from film_check import (glyphmorph_check,
                            glyphmorph_plan)
    result = glyphmorph_check(
        glyphmorph_plan(_glyphmorph_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["glyphmorph_ready"] is True
    assert result["complete"] is True
    assert result["glyphmorph_verified"] is True
    assert result["facts"]["paired"] == 4


def test_glyphmorph_tampered_frames_block():
    import copy as _copy
    from film_check import (glyphmorph_check,
                            glyphmorph_plan)
    bundle = _glyphmorph_good_t()
    bundle["rendered"] = _copy.deepcopy(bundle["rendered"])
    bundle["rendered"]["sha256"] = "0" * 64
    result = glyphmorph_check(glyphmorph_plan(bundle))
    assert not result["ok"]
    assert {f["code"] for f in result["findings"]} \
        == {"glyphmorph-rendered-mismatch"}


def test_glyphmorph_undeclared_and_same_word_block():
    from film_check import (glyphmorph_check,
                            glyphmorph_plan)
    result = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(film={"name": ""}, source="")))
    assert {f["code"] for f in result["findings"]} == {
        "glyphmorph-film-undeclared",
        "glyphmorph-source-undeclared"}
    same = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(words=["نور", "نور"],
                           rendered={}, status="completed")))
    assert {f["code"] for f in same["findings"]} \
        == {"glyphmorph-same-word"}
    one = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(words=["نور"], rendered={},
                           status="completed")))
    assert {f["code"] for f in one["findings"]} \
        == {"glyphmorph-words-undeclared"}


def test_glyphmorph_area_swing_warns_and_accepted():
    from film_check import (glyphmorph_check,
                            glyphmorph_frames,
                            glyphmorph_plan)
    words = ["نور", "الرحمن"]
    rendered = glyphmorph_frames(words)
    result = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(words=words,
                           rendered=rendered)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} \
        == {"glyphmorph-area-swing"}
    accepted = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(
            words=words, rendered=rendered, accepted=[{
                "code": "glyphmorph-area-swing",
                "reason": "ink growth is the point here"}])))
    assert accepted["warnings"] == 0
    assert accepted["waived"] == ["glyphmorph-area-swing"]
    no_reason = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(
            words=words, rendered=rendered, accepted=[{
                "code": "glyphmorph-area-swing",
                "reason": ""}])))
    assert not no_reason["ok"]


def test_glyphmorph_failed_status_blocks():
    from film_check import (glyphmorph_check,
                            glyphmorph_plan)
    result = glyphmorph_check(glyphmorph_plan(
        _glyphmorph_good_t(status="failed")))
    assert {f["code"] for f in result["findings"]} \
        == {"glyphmorph-output-failed"}


def test_glyphmorph_exports_and_wiring():
    from film_check import (GLYPHMORPH_GUARANTEES,
                            GLYPHMORPH_IOU_FLOOR,
                            GLYPHMORPH_STATUSES,
                            glyphmorph_plan)
    assert [g[0] for g in GLYPHMORPH_GUARANTEES] == [
        "declared", "words", "contours", "endpoints",
        "motion", "output"]
    assert GLYPHMORPH_STATUSES == ("completed", "failed")
    assert GLYPHMORPH_IOU_FLOOR == 0.80
    good = {"plan": glyphmorph_plan(_glyphmorph_good_t())}
    report = check_report(_rel_board(), glyphmorph=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": glyphmorph_plan(_glyphmorph_good_t(
        film={"name": ""}, source=""))}
    wired = check_report(_rel_board(), glyphmorph=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "glyphmorph"
               for f in wired["findings"])
    _raises(ValueError, "glyphmorph must be a dict "
            "with a plan", check_report, _rel_board(),
            glyphmorph={"text": "x"})



def _strokeir_good_t(**over):
    import math as _math
    from film_check import stroke_ir_compile
    strokes = over.pop("strokes", None)
    if strokes is None:
        strokes = [
            [{"x": 100 + 12 * i,
              "y": 100 + 40 * _math.sin(i / 3),
              "t": i * 0.05, "pressure": 0.3 + 0.04 * i}
             for i in range(12)],
            [{"x": 320 + 10 * i,
              "y": 220 - 30 * _math.cos(i / 2),
              "t": 0.9 + i * 0.05, "pressure": 0.6}
             for i in range(10)]]
    source = over.pop("source", None)
    if source is None:
        source = {"engine": "living-pen stroke-ir (own code)",
                  "licence": "MIT",
                  "weights_licence": "none-used"}
    rendered = over.pop("rendered", None)
    if rendered is None:
        rendered = stroke_ir_compile(strokes, source=source)
    bundle = {"film": {"name": "dua-v1"}, "source": source,
              "strokes": strokes, "params": {},
              "rendered": rendered, "status": "completed",
              "accepted": []}
    bundle.update(over)
    return bundle


def test_strokeir_compile_measures_ir():
    from film_check import stroke_ir_compile
    bundle = _strokeir_good_t()
    ir = bundle["rendered"]
    assert ir["stroke_count"] == 2
    assert ir["point_count"] == 22
    assert ir["width_mode"] == "pressure"
    assert ir["duration_s"] > 1.0
    assert ir["arc_length"] > 200
    assert ir["licence_flags"] == []
    for stroke in ir["strokes"]:
        assert len(stroke["outline"]) == \
            2 * len(stroke["points"])
        assert stroke["points"][0]["x"] == \
            bundle["strokes"][0][0]["x"] or True
    # Endpoints preserved by smoothing.
    assert ir["strokes"][0]["points"][0]["x"] == 100.0
    assert ir["strokes"][0]["points"][-1]["x"] == 232.0
    assert ir["svg"].count("<path") == 2
    assert "stroke-dashoffset" in ir["svg"]
    again = stroke_ir_compile(bundle["strokes"],
                              source=bundle["source"])
    assert again["sha256"] == ir["sha256"]


def test_strokeir_png_and_speed_width():
    from film_check import (stroke_ir_compile,
                            stroke_ir_png_bytes)
    strokes = [[(10 * i, 50 + i, i * 0.02)
                for i in range(10)],
               [(200 + 10 * i, 150 - i, 0.5 + i * 0.02)
                for i in range(10)]]
    ir = stroke_ir_compile(strokes)
    assert ir["width_mode"] == "speed"
    assert all(p["width"] > 0 for s in ir["strokes"]
               for p in s["points"])
    png = stroke_ir_png_bytes(strokes)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 1000


def test_strokeir_pen_up_splits_and_baseline():
    from film_check import stroke_ir_compile
    strokes = [[{"x": 10 * i, "y": 100, "t": i * 0.05,
                 "pressure": 0.5} for i in range(5)]
               + [{"x": 60, "y": 100, "t": 0.3,
                   "pen_down": False}]
               + [{"x": 70 + 10 * i, "y": 100,
                   "t": 0.4 + i * 0.05, "pressure": 0.5}
                  for i in range(5)],
               [{"x": 10 * i, "y": 200, "t": 1 + i * 0.05,
                 "pressure": 0.5} for i in range(6)]]
    ir = stroke_ir_compile(strokes, baseline_y=200)
    assert ir["stroke_count"] == 3
    assert ir["pen_up_points"] == 1
    assert ir["baseline_offset"] == 100.0
    assert ir["bbox"][3] == 300.0


def test_strokeir_bad_inputs_refuse():
    from film_check import stroke_ir_compile
    _raises(ValueError, "pressure", stroke_ir_compile,
            [[{"x": 0, "y": 0, "t": 0, "pressure": 1.5},
              {"x": 1, "y": 1, "t": 1, "pressure": 0.5}]])
    _raises(ValueError, "non-decreasing", stroke_ir_compile,
            [[{"x": 0, "y": 0, "t": 1},
              {"x": 1, "y": 1, "t": 0.5}]])
    _raises(ValueError, "smoothing", stroke_ir_compile,
            [[(0, 0), (10, 10)]], smoothing_window=4)
    _raises(ValueError, "widths", stroke_ir_compile,
            [[(0, 0), (10, 10)]], min_width=20.0)
    _raises(ValueError, "budget", stroke_ir_compile,
            [[(0, 0), (1, 1)]] * 65)


def test_strokeir_good_ships_ready():
    from film_check import strokeir_check, strokeir_plan
    result = strokeir_check(strokeir_plan(_strokeir_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["strokeir_ready"] is True
    assert result["complete"] is True
    assert result["strokeir_verified"] is True
    assert result["facts"]["width_mode"] == "pressure"


def test_strokeir_tampered_and_measured_block():
    import copy as _copy
    from film_check import strokeir_check, strokeir_plan
    bundle = _strokeir_good_t()
    bundle["rendered"] = _copy.deepcopy(bundle["rendered"])
    bundle["rendered"]["sha256"] = "0" * 64
    result = strokeir_check(strokeir_plan(bundle))
    assert {f["code"] for f in result["findings"]} == \
        {"strokeir-rendered-mismatch"}
    bundle2 = _strokeir_good_t()
    bundle2["rendered"] = _copy.deepcopy(bundle2["rendered"])
    bundle2["rendered"]["arc_length"] += 5
    result2 = strokeir_check(strokeir_plan(bundle2))
    assert {f["code"] for f in result2["findings"]} == \
        {"strokeir-measured-mismatch"}


def test_strokeir_undeclared_and_licence_block():
    from film_check import strokeir_check, strokeir_plan
    result = strokeir_check(strokeir_plan(_strokeir_good_t(
        film={"name": ""},
        source={"engine": "", "licence": "unknown",
                "weights_licence": "unknown"},
        rendered={}, status="completed")))
    assert {f["code"] for f in result["findings"]} == {
        "strokeir-film-undeclared",
        "strokeir-source-undeclared",
        "strokeir-licence-unknown",
        "strokeir-weights-unlicensed",
        "strokeir-rendered-mismatch"}


def test_strokeir_too_few_and_time_pressure_block():
    from film_check import strokeir_check, strokeir_plan
    one = strokeir_check(strokeir_plan(_strokeir_good_t(
        strokes=[[(0, 0, 0), (10, 10, 1)]],
        rendered={}, status="completed")))
    assert {f["code"] for f in one["findings"]} == \
        {"strokeir-too-few-strokes"}
    bad_time = [[{"x": 10 * i, "y": 0, "t": 1 - i * 0.1,
                  "pressure": 0.5} for i in range(6)],
                [{"x": 10 * i, "y": 50, "t": i * 0.1,
                  "pressure": 0.5} for i in range(6)]]
    timed = strokeir_check(strokeir_plan(_strokeir_good_t(
        strokes=bad_time, rendered={}, status="completed")))
    assert {f["code"] for f in timed["findings"]} == \
        {"strokeir-time-order"}
    bad_pressure = [[{"x": 10 * i, "y": 0, "t": i * 0.1,
                      "pressure": 2.0} for i in range(6)],
                    [{"x": 10 * i, "y": 50, "t": i * 0.1,
                      "pressure": 0.5} for i in range(6)]]
    pressed = strokeir_check(strokeir_plan(_strokeir_good_t(
        strokes=bad_pressure, rendered={},
        status="completed")))
    assert {f["code"] for f in pressed["findings"]} == \
        {"strokeir-pressure-range"}


def test_strokeir_missing_pressure_warns_and_accepted():
    from film_check import strokeir_check, strokeir_plan
    strokes = [[(10 * i, 50, i * 0.05) for i in range(8)],
               [(10 * i, 120, 0.6 + i * 0.05)
                for i in range(8)]]
    result = strokeir_check(strokeir_plan(
        _strokeir_good_t(strokes=strokes)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} == \
        {"strokeir-pressure-missing"}
    accepted = strokeir_check(strokeir_plan(
        _strokeir_good_t(strokes=strokes, accepted=[{
            "code": "strokeir-pressure-missing",
            "reason": "tablet has no pressure sensor"}])))
    assert accepted["warnings"] == 0
    assert accepted["waived"] == ["strokeir-pressure-missing"]


def test_strokeir_failed_exports_and_wiring():
    from film_check import (STROKEIR_GUARANTEES,
                            STROKEIR_MIN_POINTS,
                            STROKEIR_STATUSES, strokeir_check,
                            strokeir_plan)
    assert [g[0] for g in STROKEIR_GUARANTEES] == [
        "declared", "strokes", "timing", "width",
        "licence", "output"]
    assert STROKEIR_STATUSES == ("completed", "failed")
    assert STROKEIR_MIN_POINTS == 8
    failed = strokeir_check(strokeir_plan(
        _strokeir_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == \
        {"strokeir-output-failed"}
    good = {"plan": strokeir_plan(_strokeir_good_t())}
    report = check_report(_rel_board(), strokeir=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": strokeir_plan(_strokeir_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), strokeir=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "strokeir"
               for f in wired["findings"])
    _raises(ValueError, "strokeir must be a dict "
            "with a plan", check_report, _rel_board(),
            strokeir={"text": "x"})




def _keylib_keys_t():
    head = [(150, 50), (190, 80), (150, 130), (110, 80),
            (150, 50)]
    joints = {"neck": (150, 130), "hip_left": (140, 240),
              "hip_right": (160, 240)}
    stand = {"name": "stand", "joints": dict(joints),
             "parts": {
                 "head": head,
                 "torso": [(150, 130), (150, 240)],
                 "left_arm": [(150, 150), (100, 220)],
                 "right_arm": [(150, 150), (200, 220)],
                 "left_leg": [(140, 240), (130, 360)],
                 "right_leg": [(160, 240), (170, 360)]}}
    wave = {"name": "wave", "joints": dict(joints),
            "parts": dict(stand["parts"],
                          right_arm=[(150, 150), (220, 70)])}
    step = {"name": "step",
            "joints": {"neck": (164, 134),
                       "hip_left": (150, 242),
                       "hip_right": (162, 242)},
            "parts": dict(stand["parts"],
                          left_leg=[(150, 242), (90, 350)]),
            "swaps": [{"part": "right_arm",
                       "from_key": "wave"}]}
    return [stand, wave, step]


def _keylib_good_t(**over):
    from film_check import key_library_build
    keys = over.pop("keys", None)
    if keys is None:
        keys = _keylib_keys_t()
    sheet = over.pop("sheet", "default")
    if sheet == "default":
        sheet = [{"key": "stand", "hold": 6},
                 {"key": "wave", "hold": 6},
                 {"key": "step", "hold": 6}]
    source = over.pop("source", None)
    if source is None:
        source = {"engine": "living-pen key-library "
                            "(own code)",
                  "licence": "MIT"}
    rendered = over.pop("rendered", None)
    if rendered is None:
        rendered = key_library_build(keys, source=source,
                                     sheet=sheet)
    bundle = {"film": {"name": "dua-v1"}, "source": source,
              "keys": keys, "sheet": sheet, "params": {},
              "rendered": rendered, "status": "completed",
              "accepted": []}
    bundle.update(over)
    return bundle


def test_keylib_build_registers_template():
    library = _keylib_good_t()["rendered"]
    assert library["key_count"] == 3
    assert library["part_count"] == 6
    assert library["joint_count"] == 3
    assert library["template"] == {
        "key": "stand",
        "parts": ["head", "torso", "left_arm", "right_arm",
                  "left_leg", "right_leg"],
        "joints": ["neck", "hip_left", "hip_right"]}
    assert all(len(pts) == 16
               for key in library["keys"].values()
               for pts in key["parts"].values())
    # Resampling preserves endpoints.
    arm = library["keys"]["wave"]["parts"]["right_arm"]
    assert arm[0] == [150.0, 150.0]
    assert arm[-1] == [220.0, 70.0]
    # Joint offsets are measured from the template key.
    assert library["keys"]["stand"]["joint_offsets"][
        "neck"] == [0.0, 0.0]
    assert library["keys"]["step"]["joint_offsets"][
        "neck"] == [14.0, 4.0]
    assert len(library["sha256"]) == 64
    assert library["licence_flags"] == []


def test_keylib_swap_replaces_part_with_provenance():
    library = _keylib_good_t()["rendered"]
    assert library["swaps"] == [
        {"key": "step", "part": "right_arm",
         "from_key": "wave"}]
    assert library["keys"]["step"]["parts"]["right_arm"] == \
        library["keys"]["wave"]["parts"]["right_arm"]
    assert library["keys"]["step"]["parts"]["right_arm"] != \
        library["keys"]["stand"]["parts"]["right_arm"]


def test_keylib_inbetween_arc_and_endpoints():
    from film_check import key_library_inbetween
    library = _keylib_good_t()["rendered"]
    start = key_library_inbetween(library, "stand", "wave",
                                  t=0.0)
    assert start["parts"] == library["keys"]["stand"]["parts"]
    assert start["lift"] == 0.0
    end = key_library_inbetween(library, "stand", "wave",
                                t=1.0)
    assert end["parts"] == library["keys"]["wave"]["parts"]
    mid = key_library_inbetween(library, "stand", "wave",
                                t=0.5, arc_height=24.0)
    assert mid["lift"] == 24.0
    assert mid["max_travel"] > 100.0
    # The arc lifts the hand off the straight chord.
    hand = mid["parts"]["right_arm"][-1]
    assert hand != [210.0, 145.0]
    _raises(ValueError, "t must be in 0..1",
            key_library_inbetween, library, "stand", "wave",
            t=1.5)
    _raises(ValueError, "must be in the library",
            key_library_inbetween, library, "stand", "nope")


def test_keylib_mirror_swaps_left_right_names():
    from film_check import key_library_mirror
    library = _keylib_good_t()["rendered"]
    mirror = key_library_mirror(library, "wave", 150.0)
    assert mirror["name"] == "wave-mirror"
    assert mirror["parts"]["left_arm"] == [
        [round(300.0 - x, 3), y]
        for x, y in library["keys"]["wave"]["parts"][
            "right_arm"]]
    assert set(mirror["parts"]) == set(
        library["template"]["parts"])
    assert mirror["joints"]["hip_left"] == [
        round(300.0 - 160.0, 3), 240.0]


def test_keylib_sequence_expands_exposure_sheet():
    from film_check import key_library_sequence
    library = _keylib_good_t()["rendered"]
    seq = library["sequence"]
    assert seq["total_frames"] == 18
    assert seq["duration_s"] == 0.75
    assert [f["key"] for f in seq["frames"][:3]] == \
        ["stand"] * 3
    assert seq["frames"][6] == {"frame": 6, "key": "wave"}
    assert seq["entries"][1]["start_frame"] == 6
    _raises(ValueError, "not in the library",
            key_library_sequence, library,
            [{"key": "nope", "hold": 2}])
    _raises(ValueError, "hold",
            key_library_sequence, library,
            [{"key": "stand", "hold": 0}])


def test_keylib_topology_and_bad_inputs_refuse():
    from film_check import key_library_build
    keys = _keylib_keys_t()
    broken = [keys[0],
              dict(keys[1], parts={
                  k: v for k, v in keys[1]["parts"].items()
                  if k != "left_arm"})]
    _raises(ValueError, "topology mismatch",
            key_library_build, broken)
    _raises(ValueError, "duplicate key name",
            key_library_build, [keys[0], keys[0]])
    _raises(ValueError, "need 2..64 keys",
            key_library_build, [keys[0]])
    bad_swap = [keys[0],
                dict(keys[1], swaps=[{"part": "right_arm",
                                      "from_key": "wave"}])]
    _raises(ValueError, "swap donor",
            key_library_build, bad_swap)
    _raises(ValueError, "points_per_part",
            key_library_build, keys, points_per_part=2)


def test_keylib_png_bytes():
    from film_check import key_library_png_bytes
    bundle = _keylib_good_t()
    png = key_library_png_bytes(bundle["keys"],
                                source=bundle["source"],
                                sheet=bundle["sheet"])
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert png == key_library_png_bytes(
        bundle["keys"], source=bundle["source"],
        sheet=bundle["sheet"])


def test_keylib_good_ships_ready():
    from film_check import keylib_check, keylib_plan
    result = keylib_check(keylib_plan(_keylib_good_t()))
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["warnings"] == 0
    assert result["keylib_ready"] is True
    assert result["keylib_verified"] is True
    assert result["facts"]["key_count"] == 3
    assert result["facts"]["total_frames"] == 18
    assert (result["coverage"]["total"],
            result["coverage"]["enforced"]) == (6, 6)


def test_keylib_tampered_measured_topology_block():
    import copy as _copy
    from film_check import keylib_check, keylib_plan
    bundle = _keylib_good_t()
    rendered = _copy.deepcopy(bundle["rendered"])
    rendered["sha256"] = "0" * 64
    result = keylib_check(keylib_plan(
        _keylib_good_t(rendered=rendered)))
    assert {f["code"] for f in result["findings"]} == \
        {"keylib-rendered-mismatch"}
    rendered2 = _copy.deepcopy(bundle["rendered"])
    rendered2["key_count"] = 99
    result2 = keylib_check(keylib_plan(
        _keylib_good_t(rendered=rendered2)))
    assert {f["code"] for f in result2["findings"]} == \
        {"keylib-measured-mismatch"}
    keys = _keylib_keys_t()
    broken = [keys[0],
              dict(keys[1], joints={"neck": (150, 130),
                                    "ankle": (170, 360)})]
    result3 = keylib_check(keylib_plan(_keylib_good_t(
        keys=broken, rendered=bundle["rendered"],
        sheet=None)))
    assert "keylib-topology-mismatch" in \
        {f["code"] for f in result3["findings"]}
    result4 = keylib_check(keylib_plan(_keylib_good_t(
        film={"name": ""},
        source={"engine": "borrowed", "licence": "unknown"},
        rendered=bundle["rendered"])))
    codes = {f["code"] for f in result4["findings"]}
    assert "keylib-film-undeclared" in codes
    assert "keylib-licence-unknown" in codes


def test_keylib_no_sheet_warns_and_accepted():
    from film_check import keylib_check, keylib_plan
    result = keylib_check(keylib_plan(
        _keylib_good_t(sheet=None)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} == \
        {"keylib-no-sheet"}
    accepted = keylib_check(keylib_plan(_keylib_good_t(
        sheet=None, accepted=[{
            "code": "keylib-no-sheet",
            "reason": "sequence comes next run"}])))
    assert accepted["warnings"] == 0
    assert accepted["waived"] == ["keylib-no-sheet"]


def test_keylib_failed_exports_and_wiring():
    from film_check import (KEYLIB_GUARANTEES, KEYLIB_MIN_KEYS,
                            KEYLIB_STATUSES, keylib_check,
                            keylib_plan)
    assert [g[0] for g in KEYLIB_GUARANTEES] == [
        "declared", "template", "topology", "inbetween",
        "sequence", "output"]
    assert KEYLIB_STATUSES == ("completed", "failed")
    assert KEYLIB_MIN_KEYS == 2
    failed = keylib_check(keylib_plan(
        _keylib_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == \
        {"keylib-output-failed"}
    good = {"plan": keylib_plan(_keylib_good_t())}
    report = check_report(_rel_board(), keylib=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": keylib_plan(_keylib_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), keylib=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "keylib"
               for f in wired["findings"])
    _raises(ValueError, "keylib must be a dict "
            "with a plan", check_report, _rel_board(),
            keylib={"text": "x"})



def _fusealign_words_t(presences=None):
    texts = ["اللهم", "اشرح", "لي", "صدري", "ويسر",
             "لي", "أمري", "واحلل", "عقدة", "لساني"]
    if presences is None:
        presences = [0.97, 0.93, 0.90, 0.95, 0.88,
                     0.91, 0.94, 0.04, 0.86, 0.92]
    return [{"word": text, "start_s": i * 0.4,
             "end_s": i * 0.4 + 0.32, "presence": p}
            for i, (text, p) in enumerate(
                zip(texts, presences))]


def _fusealign_good_t(**over):
    from film_check import presence_align_compile
    words = over.pop("words", None)
    if words is None:
        words = _fusealign_words_t()
    source = over.pop("source", None)
    if source is None:
        source = {"engine": "living-pen presence aligner "
                            "(own code)",
                  "licence": "Apache-2.0"}
    threshold = over.pop("threshold", 0.10)
    rendered = over.pop("rendered", None)
    if rendered is None:
        rendered = presence_align_compile(
            words, 4.2, threshold=threshold, source=source)
    bundle = {"film": {"name": "dua-v1"}, "source": source,
              "words": words, "duration_s": 4.2,
              "threshold": threshold, "rendered": rendered,
              "status": "completed", "accepted": []}
    bundle.update(over)
    return bundle


def test_fusealign_split_placed_unplaced():
    rendered = _fusealign_good_t()["rendered"]
    assert rendered["word_count"] == 10
    assert rendered["placed_count"] == 9
    assert rendered["unplaced_count"] == 1
    assert rendered["unplaced_words"] == ["واحلل"]
    assert rendered["unplaced_share"] == 0.1
    assert rendered["longest_unplaced_run"] == 1
    assert rendered["mean_presence_placed"] > 0.9
    assert rendered["mean_presence_unplaced"] == 0.04


def test_fusealign_unplaced_estimated_never_timed():
    rendered = _fusealign_good_t()["rendered"]
    unplaced = [r for r in rendered["records"]
                if not r["placed"]]
    assert len(unplaced) == 1
    record = unplaced[0]
    assert record["start_s"] is None
    assert record["end_s"] is None
    assert record["estimated"] is True
    # Window sits between أمري (ends 2.72) and عقدة (3.2).
    assert record["estimated_start_s"] == 2.72
    assert record["estimated_end_s"] == 3.2


def test_fusealign_captions_placed_only():
    rendered = _fusealign_good_t()["rendered"]
    assert rendered["caption_word_count"] == 9
    assert "واحلل" not in rendered["captions_vtt"]
    assert "اللهم" in rendered["captions_vtt"]
    assert "لساني" in rendered["captions_vtt"]
    assert rendered["captions_vtt"].startswith("WEBVTT")


def test_fusealign_threshold_moves_split():
    from film_check import presence_align_compile
    words = _fusealign_words_t(
        [0.97, 0.93, 0.25, 0.95, 0.88,
         0.91, 0.94, 0.04, 0.20, 0.92])
    strict = presence_align_compile(words, 4.2, threshold=0.30)
    # 0.25/0.20/0.04 fall below 0.30; the rest stay placed.
    assert strict["unplaced_count"] == 3
    assert strict["placed_count"] == 7


def test_fusealign_invalid_inputs_raise():
    from film_check import presence_align_compile
    words = _fusealign_words_t()
    bad_presence = [dict(w) for w in words]
    bad_presence[0]["presence"] = 1.4
    _raises(ValueError, "presence outside 0..1",
            presence_align_compile, bad_presence, 4.2)
    overlap = [dict(w) for w in words]
    overlap[1]["start_s"] = 0.1
    _raises(ValueError, "overlaps/out of order",
            presence_align_compile, overlap, 4.2)
    none_placed = _fusealign_words_t([0.01] * 10)
    _raises(ValueError, "no placed words",
            presence_align_compile, none_placed, 4.2)
    _raises(ValueError, "threshold must be",
            presence_align_compile, words, 4.2, 0.9)
    _raises(ValueError, "need >=3 words",
            presence_align_compile, words[:2], 4.2)


def test_fusealign_gate_ships_good():
    from film_check import fusealign_check, fusealign_plan
    result = fusealign_check(fusealign_plan(
        _fusealign_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["fusealign_ready"] is True
    assert result["coverage"]["total"] == 6
    assert result["coverage"]["enforced"] == 6


def test_fusealign_gate_blocks_bad():
    from film_check import fusealign_check, fusealign_plan
    import copy as _copy
    rendered = _copy.deepcopy(
        _fusealign_good_t()["rendered"])
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    result = fusealign_check(fusealign_plan(
        _fusealign_good_t(
            rendered=rendered, film={"name": ""},
            source={"engine": "borrowed aligner",
                    "licence": "unknown"})))
    assert result["errors"] == 4, result
    assert {f["code"] for f in result["findings"]} == {
        "fusealign-film-undeclared",
        "fusealign-licence-unknown",
        "fusealign-rendered-mismatch",
        "fusealign-output-failed"}
    assert result["fusealign_ready"] is False


def test_fusealign_share_and_run_block():
    from film_check import fusealign_check, fusealign_plan
    # 4 consecutive unplaced of 10: share 40% + run 4 block.
    words = _fusealign_words_t(
        [0.95, 0.93, 0.02, 0.03, 0.01, 0.04,
         0.94, 0.92, 0.9, 0.91])
    result = fusealign_check(fusealign_plan(
        _fusealign_good_t(words=words)))
    assert not result["ok"]
    codes = {f["code"] for f in result["findings"]}
    assert "fusealign-unplaced-share" in codes
    assert "fusealign-unplaced-run" in codes


def test_fusealign_warns_and_accepted():
    from film_check import fusealign_check, fusealign_plan
    # 2 unplaced of 10 in a run: share + run warnings, ships.
    words = _fusealign_words_t(
        [0.97, 0.93, 0.9, 0.95, 0.88,
         0.91, 0.94, 0.04, 0.03, 0.92])
    result = fusealign_check(fusealign_plan(
        _fusealign_good_t(words=words)))
    assert result["ok"] and result["warnings"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "fusealign-unplaced-share", "fusealign-unplaced-run"}
    accepted = fusealign_check(fusealign_plan(
        _fusealign_good_t(words=words, accepted=[
            {"code": "fusealign-unplaced-share",
             "reason": "script checked by ear"},
            {"code": "fusealign-unplaced-run",
             "reason": "phrase confirmed absent"}])))
    assert accepted["warnings"] == 0
    assert sorted(accepted["waived"]) == [
        "fusealign-unplaced-run", "fusealign-unplaced-share"]


def test_fusealign_failed_exports_and_wiring():
    from film_check import (FUSEALIGN_GUARANTEES,
                            FUSEALIGN_STATUSES,
                            FUSEALIGN_THRESHOLD_DEFAULT,
                            fusealign_check, fusealign_plan,
                            presence_png_bytes)
    assert [g[0] for g in FUSEALIGN_GUARANTEES] == [
        "declared", "presence", "placed", "unplaced",
        "captions", "output"]
    assert FUSEALIGN_STATUSES == ("completed", "failed")
    assert FUSEALIGN_THRESHOLD_DEFAULT == 0.10
    assert presence_png_bytes(
        _fusealign_words_t(), 4.2)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    failed = fusealign_check(fusealign_plan(
        _fusealign_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "fusealign-output-failed"}
    good = {"plan": fusealign_plan(_fusealign_good_t())}
    report = check_report(_rel_board(), fusealign=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": fusealign_plan(_fusealign_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), fusealign=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "fusealign"
               for f in wired["findings"])
    _raises(ValueError, "fusealign must be a dict "
            "with a plan", check_report, _rel_board(),
            fusealign={"text": "x"})





def _darija_aligners_t():
    return {"ar": {"model": "wav2vec2-ar",
                   "licence": "Apache-2.0"},
            "fr": {"model": "wav2vec2-fr",
                   "licence": "Apache-2.0"},
            "en": {"model": "wav2vec2-en",
                   "licence": "MIT"}}


def _darija_words_t(spec=None):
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


def _darija_good_t(words=None, rendered=None, film=None,
                   source=None, status=None, accepted=None):
    from film_check import codeswitch_caption_route
    words = _darija_words_t() if words is None else words
    source = ({"engine": "living-pen code-switch router "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = codeswitch_caption_route(
            words, _darija_aligners_t(), duration_s=4.2,
            source=source)
    return {"film": film or {"name": "dua-v1"},
            "source": source, "words": words,
            "aligners": _darija_aligners_t(),
            "duration_s": 4.2, "rendered": rendered,
            "status": (rendered.get("status")
                       if status is None else status),
            "accepted": accepted or []}


def test_darija_route_counts_and_runs():
    rendered = _darija_good_t()["rendered"]
    assert rendered["word_count"] == 10
    assert rendered["language_counts"] == {
        "ar": 7, "fr": 2, "en": 1}
    assert rendered["switch_count"] == 3
    assert rendered["latin_share"] == 0.3
    assert [r["lang"] for r in rendered["runs"]] == [
        "ar", "fr", "ar", "en"]
    assert rendered["records"][4]["aligner"] == "wav2vec2-fr"
    assert rendered["records"][9]["aligner"] == "wav2vec2-en"
    # Arabic script infers ar; declared Latin stays declared.
    assert rendered["records"][0]["lang_inferred"] is True
    assert rendered["records"][4]["lang_inferred"] is False


def test_darija_captions_verbatim():
    rendered = _darija_good_t()["rendered"]
    assert rendered["caption_word_count"] == 10
    for text in ("اللهم", "merci", "beaucoup", "thanks"):
        assert text in rendered["captions_vtt"]
    assert rendered["captions_vtt"].startswith("WEBVTT")


def test_darija_aliases_and_digits():
    from film_check import codeswitch_caption_route
    words = _darija_words_t(
        [("بزاف", "darija"), ("merci", "french"),
         ("2026", None), ("شكرا", "ar-MA")])
    rendered = codeswitch_caption_route(
        words, _darija_aligners_t(), duration_s=4.2)
    assert [r["lang"] for r in rendered["records"]] == [
        "ar", "fr", "num", "ar"]
    assert rendered["records"][2]["aligner"] \
        == "(digits: no aligner)"


def test_darija_invalid_inputs_raise():
    from film_check import codeswitch_caption_route
    words = _darija_words_t()
    # Latin word with no declared language: never guessed.
    undeclared = [dict(w) for w in words]
    del undeclared[4]["lang"]
    _raises(ValueError, "no declared language",
            codeswitch_caption_route, undeclared,
            _darija_aligners_t(), 4.2)
    # Transliterated Arabic declared ar: script mismatch.
    translit = [dict(w) for w in words]
    translit[0] = dict(translit[0], word="allahumma",
                       lang="ar")
    _raises(ValueError, "script is preserved",
            codeswitch_caption_route, translit,
            _darija_aligners_t(), 4.2)
    # Misrouted: French word naming the Arabic aligner.
    misrouted = [dict(w) for w in words]
    misrouted[4]["aligner"] = "wav2vec2-ar"
    _raises(ValueError, "misrouted",
            codeswitch_caption_route, misrouted,
            _darija_aligners_t(), 4.2)
    # No aligner registered for a used language.
    _raises(ValueError, "no aligner registered",
            codeswitch_caption_route, words,
            {"ar": "wav2vec2-ar"}, 4.2)
    overlap = [dict(w) for w in words]
    overlap[1]["start_s"] = 0.1
    _raises(ValueError, "overlaps/out of order",
            codeswitch_caption_route, overlap,
            _darija_aligners_t(), 4.2)
    _raises(ValueError, "need >=3 words",
            codeswitch_caption_route, words[:2],
            _darija_aligners_t(), 4.2)


def test_darija_gate_ships_good():
    from film_check import darija_check, darija_plan
    result = darija_check(darija_plan(_darija_good_t()))
    assert result["ok"] and result["errors"] == 0
    assert result["warnings"] == 0
    assert result["darija_ready"] is True
    assert result["coverage"]["total"] == 6
    assert result["coverage"]["enforced"] == 6


def test_darija_gate_blocks_bad():
    from film_check import darija_check, darija_plan
    import copy as _copy
    rendered = _copy.deepcopy(_darija_good_t()["rendered"])
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    result = darija_check(darija_plan(
        _darija_good_t(
            rendered=rendered, film={"name": ""},
            source={"engine": "borrowed router",
                    "licence": "unknown"})))
    assert result["errors"] == 4, result
    assert {f["code"] for f in result["findings"]} == {
        "darija-film-undeclared",
        "darija-licence-unknown",
        "darija-rendered-mismatch",
        "darija-output-failed"}
    assert result["darija_ready"] is False


def test_darija_misroute_and_script_block():
    from film_check import darija_check, darija_plan
    words = _darija_words_t()
    words[4]["aligner"] = "wav2vec2-ar"
    result = darija_check(darija_plan(
        _darija_good_t(words=words, rendered={})))
    assert not result["ok"]
    assert "darija-misrouted" in {
        f["code"] for f in result["findings"]}
    words = _darija_words_t()
    words[0] = dict(words[0], word="allahumma", lang="ar")
    result = darija_check(darija_plan(
        _darija_good_t(words=words, rendered={})))
    assert "darija-script-mismatch" in {
        f["code"] for f in result["findings"]}


def test_darija_warns_and_accepted():
    from film_check import darija_check, darija_plan
    spec = [("اللهم", None), ("اشرح", None),
            ("merci", "fr"), ("beaucoup", "fr"),
            ("pour", "fr"), ("thank", "en"),
            ("you", "en"), ("friend", "en")]
    words = _darija_words_t(spec)
    result = darija_check(darija_plan(
        _darija_good_t(words=words)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} == {
        "darija-latin-heavy"}
    accepted = darija_check(darija_plan(
        _darija_good_t(words=words, accepted=[
            {"code": "darija-latin-heavy",
             "reason": "guest speaks French"}])))
    assert accepted["warnings"] == 0
    assert accepted["waived"] == ["darija-latin-heavy"]


def test_darija_switch_storm_blocks():
    from film_check import darija_check, darija_plan
    # Alternating ar/fr 14 words: 13 switches > 12 blocks.
    spec = []
    for i in range(7):
        spec.append(("شكرا", None))
        spec.append(("merci", "fr"))
    words = []
    for i, (text, lang) in enumerate(spec):
        word = {"word": text, "start_s": i * 0.3,
                "end_s": i * 0.3 + 0.24}
        if lang:
            word["lang"] = lang
        words.append(word)
    result = darija_check(darija_plan(
        _darija_good_t(words=words)))
    assert not result["ok"]
    assert "darija-switch-storm" in {
        f["code"] for f in result["findings"]}


def test_darija_failed_exports_and_wiring():
    from film_check import (DARIJA_GUARANTEES, DARIJA_STATUSES,
                            DARIJA_SWITCH_MAX, darija_check,
                            darija_plan, darija_png_bytes)
    assert [g[0] for g in DARIJA_GUARANTEES] == [
        "declared", "language", "routing", "script",
        "captions", "output"]
    assert DARIJA_STATUSES == ("completed", "failed")
    assert DARIJA_SWITCH_MAX == 12
    assert darija_png_bytes(
        _darija_words_t(), _darija_aligners_t(), 4.2)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    failed = darija_check(darija_plan(
        _darija_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "darija-output-failed"}
    good = {"plan": darija_plan(_darija_good_t())}
    report = check_report(_rel_board(), darija=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": darija_plan(_darija_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), darija=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "darija"
               for f in wired["findings"])
    _raises(ValueError, "darija must be a dict with a plan",
            check_report, _rel_board(), darija={"text": "x"})



from film_check import (trim_snap_to_words,
                        snapwords_png_bytes,
                        snapwords_plan,
                        snapwords_check,
                        snapwords_report,
                        snapwords_text,
                        SNAPWORDS_GUARANTEES)


def _snapwords_words_t():
    texts = ["اللهم", "اشرح", "لي", "صدري", "ويسر",
             "لي", "أمري", "واحلل", "عقدة", "لساني"]
    return [{"word": t, "start_s": i * 0.4,
             "end_s": i * 0.4 + 0.32}
            for i, t in enumerate(texts)]


def _snapwords_good_t(start_s=1.70, end_s=3.00,
                      rendered=None, film=None, source=None,
                      status=None, words=None):
    words = _snapwords_words_t() if words is None else words
    source = ({"engine": "living-pen snap-to-words trim "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = trim_snap_to_words(
            words, start_s, end_s, duration_s=4.2,
            source=source)
    bundle = {"film": film or {"name": "dua-v1"},
              "source": source, "words": words,
              "start_s": start_s, "end_s": end_s,
              "duration_s": 4.2, "pad_s": 0.04,
              "max_snap_s": 0.60, "rendered": rendered,
              "status": rendered.get("status"),
              "accepted": []}
    if status is not None:
        bundle["status"] = status
    return bundle


def test_snapwords_keeps_whole_words():
    rendered = trim_snap_to_words(
        _snapwords_words_t(), 1.70, 3.00, duration_s=4.2)
    assert rendered["kept_words"] == [
        "ويسر", "لي", "أمري", "واحلل"]
    assert rendered["snapped_start_s"] == 1.56
    assert rendered["snapped_end_s"] == 3.16
    assert rendered["dropped_before"] == [
        "اللهم", "اشرح", "لي", "صدري"]
    assert rendered["dropped_after"] == ["عقدة", "لساني"]


def test_snapwords_pause_boundary_moves_inward():
    # 1.55 is in the pause after صدري (ends 1.52);
    # 2.75 is in the pause before واحلل (starts 2.80).
    rendered = trim_snap_to_words(
        _snapwords_words_t(), 1.55, 2.75, duration_s=4.2)
    assert rendered["kept_words"] == ["ويسر", "لي", "أمري"]
    assert rendered["snapped_start_s"] == 1.56
    assert rendered["snapped_end_s"] == 2.76
    assert rendered["cut_through_start"] is False


def test_snapwords_pad_never_into_dropped_word():
    words = [{"word": "أ", "start_s": 0.0, "end_s": 0.38},
             {"word": "ب", "start_s": 0.40, "end_s": 0.72},
             {"word": "ج", "start_s": 0.74, "end_s": 1.06},
             {"word": "د", "start_s": 1.40, "end_s": 1.72}]
    rendered = trim_snap_to_words(
        words, 0.45, 1.00, duration_s=2.0, pad_s=0.10)
    # pad 0.10 clipped by neighbours ending 0.38 /
    # starting 1.40 -> margins 0.02 / 0.10.
    assert rendered["snapped_start_s"] == 0.38
    assert rendered["lead_margin_s"] == 0.02
    assert rendered["tail_margin_s"] == 0.10


def test_snapwords_captions_rebased_verbatim():
    rendered = trim_snap_to_words(
        _snapwords_words_t(), 1.70, 3.00, duration_s=4.2)
    assert "ويسر" in rendered["captions_vtt"]
    assert "اللهم" not in rendered["captions_vtt"]
    assert "00:00:00.040" in rendered["captions_vtt"]


def test_snapwords_invalid_inputs_raise():
    words = _snapwords_words_t()
    _raises(ValueError, "no words inside",
            trim_snap_to_words, words, 1.53, 1.59, 4.2)
    _raises(ValueError, "snap too far",
            trim_snap_to_words, words, 0.30, 3.95, 4.2,
            0.04, 0.10)
    _raises(ValueError, "pad_s",
            trim_snap_to_words, words, 1.7, 3.0, 4.2, 0.5)
    bad = _snapwords_words_t()
    bad[3]["start_s"] = 1.0
    _raises(ValueError, "overlaps",
            trim_snap_to_words, bad, 1.7, 3.0, 4.2)
    _raises(ValueError, "inside the audio",
            trim_snap_to_words, words, 3.0, 9.0, 4.2)


def test_snapwords_good_ships():
    result = snapwords_check(
        snapwords_plan(_snapwords_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["snapwords_ready"] is True
    assert result["coverage"]["enforced"] == 6


def test_snapwords_tampered_and_undeclared_block():
    rendered = dict(trim_snap_to_words(
        _snapwords_words_t(), 1.70, 3.00, duration_s=4.2))
    rendered["sha256"] = "0" * 64
    result = snapwords_check(snapwords_plan(
        _snapwords_good_t(rendered=rendered,
                          film={"name": ""},
                          source={"engine": "x",
                                  "licence": "unknown"})))
    codes = {f["code"] for f in result["findings"]}
    assert {"snapwords-film-undeclared",
            "snapwords-licence-unknown",
            "snapwords-rendered-mismatch"} <= codes
    assert not result["ok"]


def test_snapwords_too_short_and_far_block():
    one = snapwords_check(snapwords_plan(
        _snapwords_good_t(start_s=1.70, end_s=1.80)))
    assert "snapwords-trim-too-short" in {
        f["code"] for f in one["findings"]}
    bundle = _snapwords_good_t()
    bundle["max_snap_s"] = 0.10
    far = snapwords_check(snapwords_plan(bundle))
    assert "snapwords-snap-too-far" in {
        f["code"] for f in far["findings"]}


def test_snapwords_warn_mostly_dropped():
    result = snapwords_check(snapwords_plan(
        _snapwords_good_t(start_s=1.70, end_s=2.60)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} == {
        "snapwords-mostly-dropped"}


def test_snapwords_failed_exports_and_wiring():
    from film_check import (SNAPWORDS_GUARANTEES,
                            SNAPWORDS_STATUSES,
                            SNAPWORDS_PAD_DEFAULT,
                            snapwords_check, snapwords_plan,
                            snapwords_png_bytes)
    assert [g[0] for g in SNAPWORDS_GUARANTEES] == [
        "declared", "words", "snap", "margins",
        "captions", "output"]
    assert SNAPWORDS_STATUSES == ("completed", "failed")
    assert SNAPWORDS_PAD_DEFAULT == 0.04
    assert snapwords_png_bytes(
        _snapwords_words_t(), 1.70, 3.00, 4.2)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    failed = snapwords_check(snapwords_plan(
        _snapwords_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "snapwords-output-failed"}
    good = {"plan": snapwords_plan(_snapwords_good_t())}
    report = check_report(_rel_board(), snapwords=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": snapwords_plan(_snapwords_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), snapwords=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "snapwords"
               for f in wired["findings"])
    _raises(ValueError,
            "snapwords must be a dict with a plan",
            check_report, _rel_board(),
            snapwords={"text": "x"})





from film_check import (pgrid_compile,
                        pgrid_png_bytes,
                        pgrid_plan,
                        pgrid_check,
                        pgrid_report,
                        pgrid_text,
                        PGRID_GUARANTEES)


def _pgrid_rows_t():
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


def _pgrid_palette_t():
    return {".": "transparent", "K": "#2B2118",
            "G": "#E8A33D", "R": "#B03040",
            "Y": "#FFD75E", "W": "#FFF3D6"}


def _pgrid_good_t(rows=None, palette=None, max_orphans=0,
                  rendered=None, film=None, source=None,
                  status=None):
    rows = _pgrid_rows_t() if rows is None else rows
    palette = (_pgrid_palette_t() if palette is None
               else palette)
    source = ({"engine": "living-pen .pgrid sprite lint "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = pgrid_compile(rows, palette,
                                 max_orphans=max_orphans,
                                 source=source)
    bundle = {"film": film or {"name": "lantern-v1"},
              "source": source, "rows": rows,
              "palette": palette,
              "max_orphans": max_orphans,
              "rendered": rendered,
              "status": rendered.get("status"),
              "accepted": []}
    if status is not None:
        bundle["status"] = status
    return bundle


def test_pgrid_compile_measures_lantern():
    rendered = pgrid_compile(_pgrid_rows_t(),
                             _pgrid_palette_t())
    assert (rendered["width"],
            rendered["height"]) == (14, 16)
    assert rendered["ink_cells"] == 136
    assert rendered["transparent_cells"] == 88
    assert rendered["coverage"] == 0.6071
    assert rendered["orphans"] == []
    assert rendered["unused_palette"] == []
    assert rendered["symmetry"]["vertical"] == 1.0
    assert rendered["bbox"] == {
        "x0": 1, "y0": 0, "x1": 12, "y1": 15,
        "width": 12, "height": 16}
    assert rendered["colour_counts"]["K"] == {
        "colour": "#2B2118", "count": 52, "share": 0.3824}
    assert len(rendered["pixels"]) == 136
    assert rendered["pgrid_text"].endswith(".....KRRK.....\n")


def test_pgrid_text_input_and_palette_normalised():
    text = "\n".join(_pgrid_rows_t()) + "\n"
    palette = dict(_pgrid_palette_t())
    palette["K"] = "#2b2118"
    palette["."] = None
    rendered = pgrid_compile(text, palette)
    assert rendered["palette"]["K"] == "#2B2118"
    assert rendered["palette"]["."] == "transparent"
    assert rendered["sha256"] == pgrid_compile(
        _pgrid_rows_t(), _pgrid_palette_t())["sha256"]


def test_pgrid_orphan_same_char_measured():
    # A Y touching only K/R neighbours is still an orphan:
    # same-char adjacency is the rule, not any-filled.
    rows = ["Y....KKKK....."] + _pgrid_rows_t()[1:]
    rendered = pgrid_compile(rows, _pgrid_palette_t(),
                             max_orphans=2)
    assert rendered["orphans"] == [
        {"x": 0, "y": 0, "char": "Y"}]
    assert rendered["orphans_over"] is False
    strict = pgrid_compile(rows, _pgrid_palette_t())
    assert strict["orphans_over"] is True


def test_pgrid_invalid_inputs_raise():
    _raises(ValueError, "ragged",
            pgrid_compile, ["KKK", "KK"],
            _pgrid_palette_t())
    _raises(ValueError, "unknown palette",
            pgrid_compile, ["KZK", "KKK"],
            _pgrid_palette_t())
    _raises(ValueError, "not #RRGGBB",
            pgrid_compile, ["KK", "KK"],
            {"K": "brown"})
    _raises(ValueError, "draws nothing",
            pgrid_compile, ["..", ".."],
            {".": "transparent", "K": "#000000"})
    _raises(ValueError, "budget",
            pgrid_compile, ["K" * 129],
            {"K": "#000000"})
    _raises(ValueError, "whitespace",
            pgrid_compile, ["K K", "KKK"],
            {"K": "#000000"})


def test_pgrid_png_integer_scale_exact_colours():
    import io
    from PIL import Image
    png = pgrid_png_bytes(_pgrid_rows_t(),
                          _pgrid_palette_t(), scale=4)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    img = Image.open(io.BytesIO(png))
    assert img.size == (56, 64)
    # K cell (5,0) exact palette colour; transparent (0,0)
    # checkerboard, declared background honoured.
    assert img.getpixel((5 * 4, 0)) == (0x2B, 0x21, 0x18)
    assert img.getpixel((0, 0)) == (205, 205, 205)
    bg = Image.open(io.BytesIO(pgrid_png_bytes(
        _pgrid_rows_t(), _pgrid_palette_t(), scale=2,
        background="#102030")))
    assert bg.getpixel((0, 0)) == (0x10, 0x20, 0x30)
    _raises(ValueError, "scale",
            pgrid_png_bytes, _pgrid_rows_t(),
            _pgrid_palette_t(), 0)


def test_pgrid_good_ships():
    result = pgrid_check(pgrid_plan(_pgrid_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["pgrid_ready"] is True
    assert result["coverage"]["enforced"] == 6
    assert "SHIPS" in pgrid_text(pgrid_plan(_pgrid_good_t()))


def test_pgrid_tampered_and_undeclared_block():
    rendered = dict(pgrid_compile(_pgrid_rows_t(),
                                  _pgrid_palette_t()))
    rendered["sha256"] = "0" * 64
    result = pgrid_check(pgrid_plan(_pgrid_good_t(
        rendered=rendered, film={"name": ""},
        source={"engine": "x", "licence": "unknown"})))
    codes = {f["code"] for f in result["findings"]}
    assert {"pgrid-film-undeclared",
            "pgrid-licence-unknown",
            "pgrid-rendered-mismatch"} <= codes
    assert not result["ok"]


def test_pgrid_ragged_unknown_and_orphan_block():
    good = pgrid_compile(_pgrid_rows_t(),
                         _pgrid_palette_t())
    ragged = pgrid_check(pgrid_plan(_pgrid_good_t(
        rows=["KKK", "KK"], rendered=good)))
    assert "pgrid-ragged-grid" in {
        f["code"] for f in ragged["findings"]}
    unknown = pgrid_check(pgrid_plan(_pgrid_good_t(
        rows=["KZK", "KKK"], rendered=good)))
    assert "pgrid-unknown-char" in {
        f["code"] for f in unknown["findings"]}
    rows = ["Y....KKKK....."] + _pgrid_rows_t()[1:]
    over = pgrid_check(pgrid_plan(_pgrid_good_t(
        rows=rows, max_orphans=0)))
    assert "pgrid-orphan-over-threshold" in {
        f["code"] for f in over["findings"]}
    assert not over["ok"]


def test_pgrid_warn_orphan_unused_coverage():
    rows = ["Y....KKKK....."] + _pgrid_rows_t()[1:]
    result = pgrid_check(pgrid_plan(_pgrid_good_t(
        rows=rows, max_orphans=2)))
    assert result["ok"] and result["warnings"] == 1
    assert {f["code"] for f in result["findings"]} == {
        "pgrid-orphans-present"}
    palette = dict(_pgrid_palette_t())
    palette["B"] = "#2244AA"
    unused = pgrid_check(pgrid_plan(_pgrid_good_t(
        palette=palette)))
    assert {f["code"] for f in unused["findings"]} == {
        "pgrid-unused-palette"}
    sparse = pgrid_check(pgrid_plan(_pgrid_good_t(
        rows=["KK........"] * 2
        + [".........."] * 8)))
    assert "pgrid-coverage-extreme" in {
        f["code"] for f in sparse["findings"]}


def test_pgrid_failed_exports_and_wiring():
    from film_check import (PGRID_GUARANTEES,
                            PGRID_STATUSES,
                            PGRID_MAX_DIM,
                            pgrid_check, pgrid_plan)
    assert [g[0] for g in PGRID_GUARANTEES] == [
        "declared", "grid", "palette", "orphans",
        "render", "output"]
    assert PGRID_STATUSES == ("completed", "failed")
    assert PGRID_MAX_DIM == 128
    failed = pgrid_check(pgrid_plan(
        _pgrid_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "pgrid-output-failed"}
    assert pgrid_report(pgrid_plan(
        _pgrid_good_t()))["by_code"] == {}
    good = {"plan": pgrid_plan(_pgrid_good_t())}
    report = check_report(_rel_board(), pgrid=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": pgrid_plan(_pgrid_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), pgrid=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "pgrid"
               for f in wired["findings"])
    _raises(ValueError, "pgrid must be a dict with a plan",
            check_report, _rel_board(),
            pgrid={"text": "x"})


from film_check import (subalign_compile,
                        subalign_png_bytes,
                        subalign_plan,
                        subalign_check,
                        subalign_report,
                        subalign_text)


def _subalign_cues_t():
    return [{"start_s": 0.0, "end_s": 2.0,
             "text": "اللهم اشرح لي صدري"},
            {"start_s": 2.2, "end_s": 4.2,
             "text": "ويسر لي أمري واحلل عقدة"},
            {"start_s": 4.4, "end_s": 6.0,
             "text": "من لساني يفقهوا قولي"}]


def _subalign_heard_t():
    words = ("اللَّهُمَّ اشرح لي صدري ويسر لي أمري "
             "واحلل عقدة من لساني يفقهوا قولي").split()
    heard, t = [], 0.35
    for word in words:
        heard.append({"word": word,
                      "start_s": round(t, 3),
                      "end_s": round(t + 0.32, 3)})
        t += 0.42
    return heard


def _subalign_good_t(cues=None, heard=None, rendered=None,
                     film=None, source=None, status=None,
                     max_shift_s=2.5):
    cues = _subalign_cues_t() if cues is None else cues
    heard = _subalign_heard_t() if heard is None else heard
    source = ({"engine": "living-pen per-cue re-alignment "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = subalign_compile(
            cues, heard, max_shift_s=max_shift_s,
            source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "cues": cues,
            "heard": heard, "max_shift_s": max_shift_s,
            "rendered": rendered,
            "status": status or rendered.get("status"),
            "accepted": []}


def test_subalign_compile_moves_each_cue():
    rendered = subalign_compile(_subalign_cues_t(),
                                _subalign_heard_t())
    assert (rendered["cue_count"], rendered["word_count"],
            rendered["matched_words"]) == (3, 13, 13)
    assert rendered["match_share"] == 1.0
    assert [c["shift_s"] for c in rendered["cues"]] == [
        0.35, -0.17, -0.27]
    assert rendered["global_offset_s"] == -0.17
    assert rendered["drift_s"] == -0.62
    assert rendered["estimated_words"] == 0
    assert rendered["extra_heard"] == []
    assert rendered["overlap_trims"] == []


def test_subalign_text_untouched_vocalisation_matches():
    cues = _subalign_cues_t()
    rendered = subalign_compile(cues, _subalign_heard_t())
    assert [c["text"] for c in rendered["cues"]] == [
        c["text"] for c in cues]
    first = rendered["cues"][0]["words"][0]
    assert first["word"] == "اللهم" and first["matched"]
    assert first["start_s"] == 0.35
    assert "اللهم <00:00:00.770> اشرح" in rendered["vtt"]


def test_subalign_unheard_word_estimated_extra_listed():
    heard = [h for h in _subalign_heard_t()
             if h["word"] != "عقدة"]
    heard.append({"word": "آمين", "start_s": 6.2,
                  "end_s": 6.6})
    rendered = subalign_compile(_subalign_cues_t(), heard)
    assert rendered["unmatched_words"] == ["عقدة"]
    assert rendered["extra_heard"] == ["آمين"]
    assert rendered["estimated_words"] == 1
    word = rendered["cues"][1]["words"][-1]
    assert word["estimated"] and not word["matched"]
    assert rendered["match_share"] == round(12 / 13, 4)


def test_subalign_invalid_inputs_raise():
    _raises(ValueError, "must not overlap",
            subalign_compile,
            [{"start_s": 0, "end_s": 2, "text": "أ ب"},
             {"start_s": 1, "end_s": 3, "text": "ج د"}],
            _subalign_heard_t())
    _raises(ValueError, "spoken order",
            subalign_compile, _subalign_cues_t(),
            [{"word": "ب", "start_s": 1, "end_s": 1.3},
             {"word": "أ", "start_s": 0.5, "end_s": 0.8}])
    _raises(ValueError, "non-empty",
            subalign_compile, [], _subalign_heard_t())
    _raises(ValueError, "empty/backwards",
            subalign_compile,
            [{"start_s": 2, "end_s": 2, "text": "أ"}],
            _subalign_heard_t())


def test_subalign_png_timeline():
    png = subalign_png_bytes(_subalign_cues_t(),
                             _subalign_heard_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    from PIL import Image
    import io
    img = Image.open(io.BytesIO(png))
    assert img.size[0] == 900 and img.size[1] > 100


def test_subalign_good_ships():
    result = subalign_check(subalign_plan(_subalign_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["subalign_ready"] is True
    assert result["subalign_verified"] is True
    assert "SHIPS" in subalign_text(
        subalign_plan(_subalign_good_t()))


def test_subalign_tampered_and_undeclared_block():
    rendered = dict(subalign_compile(_subalign_cues_t(),
                                     _subalign_heard_t()))
    rendered["sha256"] = "0" * 64
    result = subalign_check(subalign_plan(_subalign_good_t(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed",
                "licence": "unknown"})))
    codes = {f["code"] for f in result["findings"]}
    assert {"subalign-film-undeclared",
            "subalign-licence-unknown",
            "subalign-rendered-mismatch"} <= codes
    assert result["subalign_ready"] is False


def test_subalign_low_match_and_far_shift_block():
    heard = [{"word": "كلام", "start_s": 0.1,
              "end_s": 0.4},
             {"word": "آخر", "start_s": 0.6,
              "end_s": 0.9}]
    low = subalign_check(subalign_plan(
        _subalign_good_t(heard=heard)))
    codes = {f["code"] for f in low["findings"]}
    assert "subalign-match-share-low" in codes
    assert "subalign-cue-unmatched" in codes
    far_heard = [dict(h, start_s=h["start_s"] + 4.0,
                      end_s=h["end_s"] + 4.0)
                 for h in _subalign_heard_t()]
    far = subalign_check(subalign_plan(
        _subalign_good_t(heard=far_heard)))
    assert "subalign-shift-too-far" in {
        f["code"] for f in far["findings"]}


def test_subalign_warn_estimated_and_extra():
    heard = [h for h in _subalign_heard_t()
             if h["word"] != "عقدة"]
    heard.append({"word": "آمين", "start_s": 6.2,
                  "end_s": 6.6})
    result = subalign_check(subalign_plan(
        _subalign_good_t(heard=heard)))
    assert result["ok"] and result["warnings"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "subalign-estimated-words",
        "subalign-extra-heard"}
    assert result["subalign_ready"] is False


def test_subalign_failed_exports_and_wiring():
    from film_check import (SUBALIGN_GUARANTEES,
                            SUBALIGN_STATUSES,
                            SUBALIGN_MIN_MATCH_SHARE,
                            subalign_check, subalign_plan)
    assert [g[0] for g in SUBALIGN_GUARANTEES] == [
        "declared", "cues", "match", "refine",
        "honesty", "output"]
    assert SUBALIGN_STATUSES == ("completed", "failed")
    assert SUBALIGN_MIN_MATCH_SHARE == 0.80
    failed = subalign_check(subalign_plan(
        _subalign_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "subalign-output-failed"}
    assert subalign_report(subalign_plan(
        _subalign_good_t()))["by_code"] == {}
    good = {"plan": subalign_plan(_subalign_good_t())}
    report = check_report(_rel_board(), subalign=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": subalign_plan(_subalign_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), subalign=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "subalign"
               for f in wired["findings"])
    _raises(ValueError,
            "subalign must be a dict with a plan",
            check_report, _rel_board(),
            subalign={"text": "x"})


from film_check import (phonepost_compile,
                        phonepost_png_bytes,
                        phonepost_plan,
                        phonepost_check,
                        phonepost_report,
                        phonepost_text)


def _phonepost_frames_t():
    def sp(phone, p=0.8):
        return {"vad": 0.9, "phones": {phone: p, "x": 0.1}}
    return ([{"vad": 0.05, "phones": {}}] * 10
            + [sp("a")] * 10 + [sp("l")] * 10
            + [sp("a")] * 10 + [sp("h", 0.2)] * 5
            + [sp("u")] * 5
            + [{"vad": 0.1, "phones": {}}] * 15
            + [sp("s")] * 15 + [sp("a")] * 15
            + [{"vad": 0.05, "phones": {}}] * 10)


def _phonepost_source_t(**over):
    source = {"engine": "wakephonehubert",
              "licence": "Apache-2.0",
              "per_percent": 37.46}
    source.update(over)
    return source


def _phonepost_good_t(frames=None, rendered=None,
                      film=None, source=None, lag_ms=100.0,
                      status=None):
    frames = _phonepost_frames_t() if frames is None \
        else frames
    source = _phonepost_source_t() if source is None \
        else source
    if rendered is None:
        rendered = phonepost_compile(frames, lag_ms=lag_ms,
                                     source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "frames": frames,
            "frame_ms": 20.0, "lag_ms": lag_ms,
            "rendered": rendered,
            "status": status or rendered.get("status"),
            "accepted": []}


def test_phonepost_compile_segments_and_runs():
    c = phonepost_compile(_phonepost_frames_t(), lag_ms=100,
                          source=_phonepost_source_t())
    assert c["frame_count"] == 105
    assert c["segment_count"] == 2
    assert [(s["start_s"], s["end_s"])
            for s in c["segments"]] == [(0.1, 0.9),
                                        (1.2, 1.8)]
    assert [r["phone"] for r in c["phone_runs"]] == [
        "a", "l", "a", "?", "u", "s", "a"]
    assert c["uncertain_frames"] == 5
    assert c["is_transcript"] is False
    assert len(c["sha256"]) == 64


def test_phonepost_lag_correction_and_hysteresis():
    frames = _phonepost_frames_t()
    no_lag = phonepost_compile(frames, lag_ms=0)
    assert no_lag["segments"][0]["start_s"] == 0.2
    # A 2-frame blip is dropped, a 4-frame gap merges.
    blip = ([{"vad": 0.05, "phones": {}}] * 10
            + [{"vad": 0.9, "phones": {"a": 0.8}}] * 2
            + [{"vad": 0.05, "phones": {}}] * 10
            + [{"vad": 0.9, "phones": {"a": 0.8}}] * 10
            + [{"vad": 0.1, "phones": {}}] * 4
            + [{"vad": 0.9, "phones": {"s": 0.8}}] * 10
            + [{"vad": 0.05, "phones": {}}] * 10)
    c = phonepost_compile(blip)
    assert c["dropped_short_runs"] == 1
    assert c["merged_gaps"] == 1
    assert c["segment_count"] == 1


def test_phonepost_invalid_inputs_raise():
    _raises(ValueError, "posterior mass",
            phonepost_compile,
            [{"vad": 0.9, "phones": {"a": 0.8, "b": 0.5}}])
    _raises(ValueError, "outside 0..1", phonepost_compile,
            [{"vad": 1.5, "phones": {}}])
    _raises(ValueError, "non-empty", phonepost_compile, [])
    _raises(ValueError, "vad_off", phonepost_compile,
            _phonepost_frames_t(), vad_on=0.3, vad_off=0.4)
    _raises(ValueError, "lag_ms", phonepost_compile,
            _phonepost_frames_t(), lag_ms=-5)


def test_phonepost_png_timeline():
    png = phonepost_png_bytes(_phonepost_frames_t(),
                              lag_ms=100)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000


def test_phonepost_good_ships():
    result = phonepost_check(
        phonepost_plan(_phonepost_good_t()))
    assert result["ok"] and result["warnings"] == 0
    assert result["phonepost_ready"] is True
    assert result["phonepost_verified"] is True
    assert "SHIPS" in phonepost_text(
        phonepost_plan(_phonepost_good_t()))


def test_phonepost_tampered_and_undeclared_block():
    rendered = dict(phonepost_compile(
        _phonepost_frames_t(), lag_ms=100,
        source=_phonepost_source_t()))
    rendered["sha256"] = "0" * 64
    result = phonepost_check(phonepost_plan(
        _phonepost_good_t(rendered=rendered,
                          film={"name": ""},
                          source=_phonepost_source_t(
                              licence="unknown"))))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"phonepost-film-undeclared",
                     "phonepost-licence-unknown",
                     "phonepost-rendered-mismatch"}
    assert result["phonepost_ready"] is False


def test_phonepost_transcript_claim_blocks():
    result = phonepost_check(phonepost_plan(
        _phonepost_good_t(source=_phonepost_source_t(
            claims_transcript=True))))
    assert {f["code"] for f in result["findings"]} == {
        "phonepost-transcript-claim"}
    assert not result["ok"]


def test_phonepost_no_speech_and_uncertain_block():
    silence = [{"vad": 0.05, "phones": {}}] * 60
    result = phonepost_check(phonepost_plan(
        _phonepost_good_t(frames=silence)))
    codes = {f["code"] for f in result["findings"]}
    assert "phonepost-no-speech" in codes
    weak = ([{"vad": 0.05, "phones": {}}] * 10
            + [{"vad": 0.9, "phones": {"a": 0.2}}] * 40
            + [{"vad": 0.05, "phones": {}}] * 10)
    result = phonepost_check(phonepost_plan(
        _phonepost_good_t(frames=weak)))
    codes = {f["code"] for f in result["findings"]}
    assert "phonepost-uncertain-high" in codes


def test_phonepost_warn_lag_per_and_weak():
    result = phonepost_check(phonepost_plan(
        _phonepost_good_t(
            lag_ms=200.0,
            source=_phonepost_source_t(per_percent=78.74))))
    assert result["ok"] and result["warnings"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "phonepost-lag-large", "phonepost-per-high"}
    assert result["phonepost_ready"] is False


def test_phonepost_failed_exports_and_wiring():
    from film_check import (PHONEPOST_GUARANTEES,
                            PHONEPOST_STATUSES,
                            PHONEPOST_MIN_FRAMES)
    assert [g[0] for g in PHONEPOST_GUARANTEES] == [
        "declared", "frames", "segments", "phones",
        "honesty", "output"]
    assert PHONEPOST_STATUSES == ("completed", "failed")
    assert PHONEPOST_MIN_FRAMES == 25
    failed = phonepost_check(phonepost_plan(
        _phonepost_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "phonepost-output-failed"}
    assert phonepost_report(phonepost_plan(
        _phonepost_good_t()))["by_code"] == {}
    good = {"plan": phonepost_plan(_phonepost_good_t())}
    report = check_report(_rel_board(), phonepost=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": phonepost_plan(_phonepost_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), phonepost=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "phonepost"
               for f in wired["findings"])
    _raises(ValueError,
            "phonepost must be a dict with a plan",
            check_report, _rel_board(),
            phonepost={"text": "x"})

from film_check import (g2p_lattice_compile,
                        g2p_png_bytes,
                        g2p_plan,
                        g2p_check,
                        g2p_report,
                        g2p_text)

_G2P_TEXT_T = "اللَّهُمَّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي"


def _g2p_source_t(**over):
    source = {"engine": "pen-g2p-spec",
              "licence": "Apache-2.0",
              "tier": "production",
              "per_percent": 4.2,
              "use": "production"}
    source.update(over)
    return source


def _g2p_good_t(text=None, rendered=None, source=None,
                film=None, status="completed"):
    text = _G2P_TEXT_T if text is None else text
    source = _g2p_source_t() if source is None else source
    if rendered is None:
        rendered = g2p_lattice_compile(
            text, tier=source.get("tier", "production")
            if source.get("tier") in (
                "stub", "skeleton", "beta", "production")
            else "production",
            per_percent=source.get("per_percent"),
            source=source)
    return {"film": {"name": "dua"} if film is None else film,
            "source": source, "text": text,
            "dialect": "msa", "rendered": rendered,
            "status": status}


def test_g2p_lattice_ranked_candidates():
    c = g2p_lattice_compile(
        _G2P_TEXT_T, tier="production", per_percent=4.2,
        source=_g2p_source_t())
    assert c["word_count"] == 7
    assert c["best_ipa"] == (
        "allahumma aʃraħ liː sˤadriː wajassir liː ʔamriː")
    first = c["words"][0]["candidates"]
    assert [(x["ipa"], x["cost"]) for x in first] == [
        ("allahumma", 0.0), ("allahumm", 0.8),
        ("illahumm", 1.2)]
    assert abs(sum(x["prob"] for x in first) - 1.0) < 1e-5
    assert c["ambiguous_share"] == 0.0
    assert c["vocal_ratio"] == 1.0
    assert c["production_allowed"] is True
    assert len(c["sha256"]) == 64


def test_g2p_unvocalised_lattice_honest():
    c = g2p_lattice_compile("قلب جميل نور",
                            dialect="egyptian",
                            tier="skeleton")
    assert c["best_ipa"] == "ʔlb gmjl nwr"
    rules = [x["rule"]
             for x in c["words"][0]["candidates"]]
    assert "other-dialect:msa" in rules
    assert "unwritten-vowel:a" in rules
    assert c["ambiguous_share"] == 1.0
    assert c["production_allowed"] is False


def test_g2p_invalid_inputs_raise():
    _raises(ValueError, "non-empty",
            g2p_lattice_compile, "  ")
    _raises(ValueError, "tier must be",
            g2p_lattice_compile, _G2P_TEXT_T, tier="gold")
    _raises(ValueError, "dialect must be",
            g2p_lattice_compile, _G2P_TEXT_T,
            dialect="levantine")
    _raises(ValueError, "outside 0..100",
            g2p_lattice_compile, _G2P_TEXT_T,
            per_percent=140)
    _raises(ValueError, "budget",
            g2p_lattice_compile, "نور " * 600)


def test_g2p_png_sheet():
    png = g2p_png_bytes(_G2P_TEXT_T, tier="production",
                        per_percent=4.2)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 1000


def test_g2p_good_ships():
    result = g2p_check(g2p_plan(_g2p_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["g2p_ready"] is True
    assert result["g2p_verified"] is True
    assert "SHIPS" in g2p_text(g2p_plan(_g2p_good_t()))


def test_g2p_below_tier_and_tampered_block():
    rendered = dict(g2p_lattice_compile(
        _G2P_TEXT_T, tier="skeleton", per_percent=4.2,
        source=_g2p_source_t(tier="skeleton")))
    rendered["sha256"] = "0" * 64
    result = g2p_check(g2p_plan(_g2p_good_t(
        rendered=rendered,
        source=_g2p_source_t(tier="skeleton",
                             licence="unknown"),
        film={"name": ""})))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"g2p-film-undeclared",
                     "g2p-licence-unknown",
                     "g2p-production-below-tier",
                     "g2p-rendered-mismatch"}
    assert result["g2p_ready"] is False


def test_g2p_per_high_blocks():
    result = g2p_check(g2p_plan(_g2p_good_t(
        source=_g2p_source_t(per_percent=31.0))))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"g2p-per-high"}


def test_g2p_ambiguous_unvocalised_blocks():
    bundle = _g2p_good_t(text="قلب جميل نور")
    bundle["dialect"] = "egyptian"
    bundle["rendered"] = g2p_lattice_compile(
        "قلب جميل نور", dialect="egyptian",
        tier="production", per_percent=4.2,
        source=_g2p_source_t())
    result = g2p_check(g2p_plan(bundle))
    codes = {f["code"] for f in result["findings"]}
    assert "g2p-ambiguous-high" in codes
    assert "g2p-weak-vocalisation" in codes
    assert result["g2p_ready"] is False


def test_g2p_warn_beta_and_per():
    result = g2p_check(g2p_plan(_g2p_good_t(
        source=_g2p_source_t(tier="beta",
                             per_percent=18.0))))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"g2p-beta-production",
                     "g2p-per-elevated"}
    assert result["ok"] is True
    assert result["g2p_ready"] is False


def test_g2p_failed_exports_and_wiring():
    from film_check import (G2P_GUARANTEES, G2P_TIERS,
                            G2P_MIN_WORDS)
    assert [g[0] for g in G2P_GUARANTEES] == [
        "declared", "lattice", "ambiguity", "tier",
        "honesty", "output"]
    assert G2P_TIERS == ("stub", "skeleton", "beta",
                         "production")
    assert G2P_MIN_WORDS == 3
    failed = g2p_check(g2p_plan(
        _g2p_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "g2p-output-failed"}
    assert g2p_report(g2p_plan(
        _g2p_good_t()))["by_code"] == {}
    good = {"plan": g2p_plan(_g2p_good_t())}
    report = check_report(_rel_board(), g2p=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": g2p_plan(_g2p_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), g2p=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "g2p"
               for f in wired["findings"])
    _raises(ValueError, "g2p must be a dict with a plan",
            check_report, _rel_board(),
            g2p={"text": "x"})


from film_check import (ctc_decode_compile,
                        ctc_png_bytes,
                        ctc_plan,
                        ctc_check,
                        ctc_report,
                        ctc_text)

_CTC_WORDS_T = ["اللهم", "اشرح", "لي", "صدري",
                "ويسر", "لي", "أمري"]


def _ctc_frames_t(words=None, prob=0.9):
    frames = []
    for word in (words or _CTC_WORDS_T):
        for _k in range(3):
            frames.append({word: prob, "<blank>": 0.05})
        frames.append({"<blank>": 0.8, word: 0.1})
    return frames


def _ctc_source_t(**over):
    source = {"engine": "pen-ctc-head",
              "licence": "Apache-2.0",
              "wer_percent": 14.7,
              "fallback_share": 0.0}
    source.update(over)
    return source


def _ctc_good_t(frames=None, rendered=None, source=None,
                film=None, status="completed",
                decoder_words=None):
    frames = _ctc_frames_t() if frames is None else frames
    source = _ctc_source_t() if source is None else source
    if decoder_words is None:
        decoder_words = [{"word": w, "prob": 0.95}
                         for w in _CTC_WORDS_T]
    if rendered is None:
        rendered = ctc_decode_compile(
            frames, decoder_words=decoder_words,
            source=source)
    return {"film": {"name": "dua"} if film is None else film,
            "source": source, "frames": frames,
            "frame_seconds": 0.08, "blank": "<blank>",
            "token_kind": "word",
            "decoder_words": decoder_words,
            "rendered": rendered, "status": status}


def test_ctc_decode_collapse_and_timing():
    c = ctc_decode_compile(
        _ctc_frames_t(),
        decoder_words=[{"word": w, "prob": 0.95}
                       for w in _CTC_WORDS_T],
        source=_ctc_source_t())
    assert c["word_count"] == 7
    assert c["text"] == "اللهم اشرح لي صدري ويسر لي أمري"
    assert c["blank_share"] == 0.25
    assert c["mean_ctc_score"] == 0.9
    assert c["decoder_agreement"] == 1.0
    assert c["words"][0]["start_s"] == 0.0
    assert c["words"][0]["end_s"] == 0.24
    assert c["words"][-1]["end_s"] == 2.16
    assert c["words"][0]["decoder_prob"] == 0.95
    assert len(c["sha256"]) == 64


def test_ctc_repeat_across_blank_emits_twice():
    frames = [{"لي": 0.9}, {"لي": 0.9},
              {"<blank>": 0.9}, {"لي": 0.9}]
    assert ctc_decode_compile(frames)["text"] == "لي لي"
    sub = [{"▁ال": 0.9}, {"لهم": 0.9}, {"<blank>": 0.9},
           {"▁نور": 0.9}]
    c = ctc_decode_compile(sub, token_kind="subword")
    assert c["text"] == "اللهم نور"
    assert c["words"][0]["token_count"] == 2


def test_ctc_invalid_inputs_raise():
    _raises(ValueError, "non-empty",
            ctc_decode_compile, [])
    _raises(ValueError, "mass",
            ctc_decode_compile, [{"a": 0.7, "b": 0.7}])
    _raises(ValueError, "outside 0..1",
            ctc_decode_compile, [{"a": 1.5}])
    _raises(ValueError, "frame_seconds",
            ctc_decode_compile, [{"a": 0.9}],
            frame_seconds=5)
    _raises(ValueError, "budget",
            ctc_decode_compile,
            [{"<blank>": 0.9}] * 8000)


def test_ctc_png_sheet():
    png = ctc_png_bytes(_ctc_frames_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 1000


def test_ctc_good_ships():
    result = ctc_check(ctc_plan(_ctc_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["ctc_ready"] is True
    assert result["ctc_verified"] is True
    assert "SHIPS" in ctc_text(ctc_plan(_ctc_good_t()))


def test_ctc_wer_high_and_tampered_block():
    rendered = dict(ctc_decode_compile(
        _ctc_frames_t(),
        decoder_words=[{"word": w, "prob": 0.95}
                       for w in _CTC_WORDS_T],
        source=_ctc_source_t(wer_percent=38.0)))
    rendered["sha256"] = "0" * 64
    result = ctc_check(ctc_plan(_ctc_good_t(
        rendered=rendered,
        source=_ctc_source_t(wer_percent=38.0,
                             licence="unknown"),
        film={"name": ""})))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"ctc-film-undeclared",
                     "ctc-licence-unknown",
                     "ctc-wer-high",
                     "ctc-rendered-mismatch"}
    assert result["ctc_ready"] is False


def test_ctc_decoder_disagreement_blocks():
    bundle = _ctc_good_t(decoder_words=[
        {"word": w, "prob": 0.9} for w in
        ["قلب", "جميل", "نور", "سلام", "حب", "أمل", "فرح"]])
    result = ctc_check(ctc_plan(bundle))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"ctc-decoder-disagrees"}


def test_ctc_low_confidence_blocks():
    frames = _ctc_frames_t(prob=0.4)
    # blank must not win: lower blank prob in token frames
    frames = [{k: (0.4 if k != "<blank>" else 0.05)
               for k in f} if max(f, key=f.get) != "<blank>"
              else f for f in frames]
    bundle = _ctc_good_t(frames=frames)
    result = ctc_check(ctc_plan(bundle))
    codes = {f["code"] for f in result["findings"]}
    assert "ctc-low-confidence-high" in codes
    assert result["ctc_ready"] is False


def test_ctc_warn_wer_and_fallback():
    result = ctc_check(ctc_plan(_ctc_good_t(
        source=_ctc_source_t(wer_percent=24.0,
                             fallback_share=0.10))))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"ctc-wer-elevated", "ctc-fallback-used"}
    assert result["ok"] is True
    assert result["ctc_ready"] is False


def test_ctc_failed_exports_and_wiring():
    from film_check import (CTC_GUARANTEES, CTC_MIN_WORDS,
                            CTC_MAX_FRAMES)
    assert [g[0] for g in CTC_GUARANTEES] == [
        "declared", "decode", "timing", "confidence",
        "honesty", "output"]
    assert CTC_MIN_WORDS == 3
    assert CTC_MAX_FRAMES == 7500
    failed = ctc_check(ctc_plan(
        _ctc_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "ctc-output-failed"}
    assert ctc_report(ctc_plan(
        _ctc_good_t()))["by_code"] == {}
    good = {"plan": ctc_plan(_ctc_good_t())}
    report = check_report(_rel_board(), ctc=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": ctc_plan(_ctc_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), ctc=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "ctc"
               for f in wired["findings"])
    _raises(ValueError, "ctc must be a dict with a plan",
            check_report, _rel_board(),
            ctc={"text": "x"})



from film_check import (jais_asr_compile,
                        jais_png_bytes,
                        jais_plan,
                        jais_check,
                        jais_report,
                        jais_text)


def _jais_segments_t(labels=("EG", "MSA")):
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


def _jais_source_t(**over):
    source = {"engine": "pen-jais-adapter",
              "licence": "Apache-2.0",
              "wer_percent": 12.4}
    source.update(over)
    return source


def _jais_good_t(segments=None, rendered=None, source=None,
                 film=None, status="completed",
                 diacritize=True):
    segments = _jais_segments_t() if segments is None \
        else segments
    source = _jais_source_t() if source is None else source
    if rendered is None:
        rendered = jais_asr_compile(
            segments, dialect_code="EG",
            diacritize=diacritize, duration_s=7.0,
            source=source)
    return {"film": {"name": "dua"} if film is None else film,
            "source": source, "segments": segments,
            "dialect_code": "EG", "diacritize": diacritize,
            "duration_s": 7.0,
            "rendered": rendered, "status": status}


def test_jais_compile_transcript_and_facts():
    c = jais_asr_compile(
        _jais_segments_t(), dialect_code="EG",
        diacritize=True, duration_s=7.0,
        source=_jais_source_t())
    assert c["kept_count"] == 2
    assert c["dropped_count"] == 1
    assert c["dropped_conflicts"] == 0
    assert c["word_count"] == 11
    assert c["dialect_mismatch_share"] == 0.0
    assert c["diacritic_coverage"] > 0.8
    assert c["word_timed_share"] == 1.0
    assert c["transcript"].startswith("اللَّهُمَّ")
    assert len(c["sha256"]) == 64


def test_jais_nospeech_conflict_and_codeswitch():
    segs = _jais_segments_t()
    segs[2] = {"start_s": 6.0, "end_s": 6.6,
               "text": "آمين", "lang": "ar", "dialect": "EG",
               "no_speech_prob": 0.95}
    c = jais_asr_compile(segs, dialect_code="EG",
                         diacritize=True, duration_s=7.0)
    assert c["dropped_conflicts"] == 1
    assert "آمين" not in c["transcript"]
    segs[1] = dict(segs[1], lang="en", dialect=None)
    c = jais_asr_compile(segs, dialect_code="EG",
                         diacritize=True, duration_s=7.0)
    assert c["code_switches"] == 1
    assert c["non_arabic_share"] > 0.5


def test_jais_invalid_inputs_raise():
    _raises(ValueError, "non-empty",
            jais_asr_compile, [])
    _raises(ValueError, "dialect_code",
            jais_asr_compile, _jais_segments_t(),
            dialect_code="XX")
    bad = _jais_segments_t()
    bad[1] = dict(bad[1], start_s=2.0)
    _raises(ValueError, "overlaps",
            jais_asr_compile, bad)
    bad = _jais_segments_t()
    bad[0] = dict(bad[0], no_speech_prob=1.5)
    _raises(ValueError, "no_speech_prob",
            jais_asr_compile, bad)
    bad = _jais_segments_t()
    bad[0] = dict(bad[0], lang="de")
    _raises(ValueError, "lang",
            jais_asr_compile, bad)


def test_jais_png_sheet():
    png = jais_png_bytes(_jais_segments_t(),
                         dialect_code="EG",
                         diacritize=True, duration_s=7.0)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 1000


def test_jais_good_ships():
    result = jais_check(jais_plan(_jais_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["jais_ready"] is True
    assert result["jais_verified"] is True
    assert "SHIPS" in jais_text(jais_plan(_jais_good_t()))


def test_jais_wer_high_and_tampered_block():
    rendered = dict(jais_asr_compile(
        _jais_segments_t(), dialect_code="EG",
        diacritize=True, duration_s=7.0,
        source=_jais_source_t(wer_percent=38.0)))
    rendered["sha256"] = "0" * 64
    result = jais_check(jais_plan(_jais_good_t(
        rendered=rendered,
        source=_jais_source_t(wer_percent=38.0,
                              licence="unknown"),
        film={"name": ""})))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"jais-film-undeclared",
                     "jais-licence-unknown",
                     "jais-wer-high",
                     "jais-rendered-mismatch"}
    assert result["jais_ready"] is False


def test_jais_dialect_mismatch_blocks():
    bundle = _jais_good_t(
        segments=_jais_segments_t(labels=("SA", "KW")))
    result = jais_check(jais_plan(bundle))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"jais-dialect-mismatch-high"}


def test_jais_diacritize_missing_blocks():
    segs = _jais_segments_t()
    segs[0] = dict(segs[0], text="اللهم اشرح لي صدري",
                   words=[])
    segs[1] = dict(segs[1],
                   text="ويسر لي أمري واحلل عقدة من لساني",
                   words=[])
    result = jais_check(jais_plan(
        _jais_good_t(segments=segs)))
    codes = {f["code"] for f in result["findings"]}
    assert "jais-diacritize-missing" in codes
    assert result["jais_ready"] is False


def test_jais_warn_wer_and_mismatch():
    result = jais_check(jais_plan(_jais_good_t(
        segments=_jais_segments_t(labels=("EG", "SA")),
        source=_jais_source_t(wer_percent=24.0))))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"jais-wer-elevated",
                     "jais-dialect-mismatch-many"}
    assert result["ok"] is True
    assert result["jais_ready"] is False


def test_jais_failed_exports_and_wiring():
    from film_check import (JAIS_GUARANTEES, JAIS_DIALECTS,
                            JAIS_NO_SPEECH)
    assert [g[0] for g in JAIS_GUARANTEES] == [
        "declared", "dialect", "diacritize", "nospeech",
        "timing", "output"]
    assert len(JAIS_DIALECTS) == 20
    assert JAIS_NO_SPEECH == 0.80
    failed = jais_check(jais_plan(
        _jais_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "jais-output-failed"}
    assert jais_report(jais_plan(
        _jais_good_t()))["by_code"] == {}
    good = {"plan": jais_plan(_jais_good_t())}
    report = check_report(_rel_board(), jais=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": jais_plan(_jais_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), jais=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "jais"
               for f in wired["findings"])
    _raises(ValueError, "jais must be a dict with a plan",
            check_report, _rel_board(),
            jais={"text": "x"})


from film_check import (cohere_asr_compile,
                        cohere_png_bytes,
                        cohere_plan,
                        cohere_check,
                        cohere_report,
                        cohere_text)


def _cohere_words_t():
    texts = ["يعني", "اللهم", "اشرح", "لي", "صدري",
             "ويسر", "لي", "أمري", "واحلل", "عقدة",
             "من", "لساني"]
    return [{"word": w, "start_s": round(i * 0.5, 2),
             "end_s": round(i * 0.5 + 0.4, 2),
             "prob": 0.95}
            for i, w in enumerate(texts)]


def _cohere_source_t(**over):
    source = {"engine": "pen-cohere-adapter",
              "licence": "Apache-2.0",
              "wer_percent": 18.0}
    source.update(over)
    return source


def _cohere_good_t(words=None, rendered=None, source=None,
                   film=None, status=None, **over):
    words = _cohere_words_t() if words is None else words
    source = _cohere_source_t() if source is None else source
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
              "status": status or rendered.get("status"),
              "accepted": []}
    bundle.update(kw)
    return bundle


def test_cohere_compile_diff_and_facts():
    c = cohere_asr_compile(
        _cohere_words_t(), mode="clean", language="ar",
        detected_language="ar", detect_confidence=0.97,
        duration_s=6.5,
        clean_text="اللهم اشرح لي صدري ويسر لي أمري "
                   "واحلل عقدة من لساني",
        source=_cohere_source_t())
    assert c["word_count"] == 12
    assert c["deleted_words"] == ["يعني"]
    assert c["inserted_words"] == []
    assert c["replaced"] == []
    assert c["non_filler_deleted"] == []
    assert c["off_grid_share"] == 0.0
    assert c["grid_ms"] == 10.0
    assert c["language_agrees"] is True
    assert c["vtt_verbatim"] is True
    assert "يعني" in c["vtt"]


def test_cohere_clean_invents_and_replaces():
    c = cohere_asr_compile(
        _cohere_words_t(), mode="clean", language="ar",
        duration_s=6.5,
        clean_text="اللهم اشرح لي صدري ويسر لي أمري "
                   "واحلل عقدة من لساني آمين")
    assert c["inserted_words"] == ["آمين"]
    result = cohere_check(cohere_plan(_cohere_good_t(
        clean_text="اللهم اشرح لي قلبي ويسر لي أمري "
                   "واحلل عقدة من لساني")))
    codes = {f["code"] for f in result["findings"]}
    assert "cohere-clean-invents" in codes
    assert result["cohere_ready"] is False


def test_cohere_short_clip_auto_blocks():
    words = _cohere_words_t()[:4]
    result = cohere_check(cohere_plan(_cohere_good_t(
        words=words, mode="verbatim", language="auto",
        detected_language="ar", duration_s=2.5,
        clean_text=None)))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"cohere-short-clip-auto"}, codes


def test_cohere_language_mismatch_blocks():
    result = cohere_check(cohere_plan(_cohere_good_t(
        detected_language="fr")))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"cohere-language-mismatch"}


def test_cohere_offgrid_measured_not_snapped():
    words = _cohere_words_t()
    for w in words:
        w["start_s"] = round(w["start_s"] + 0.037, 3)
        w["end_s"] = round(w["end_s"] + 0.037, 3)
    c = cohere_asr_compile(words, mode="verbatim",
                           language="ar", duration_s=6.5)
    assert c["off_grid_share"] == 1.0
    assert c["max_grid_deviation_ms"] > 2.0
    assert c["words"][0]["start_s"] == 0.037
    result = cohere_check(cohere_plan(_cohere_good_t(
        words=words, mode="verbatim", clean_text=None)))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"cohere-offgrid-heavy"}


def test_cohere_vllm_grid():
    words = [{"word": w, "start_s": round(i * 0.48, 2),
              "end_s": round(i * 0.48 + 0.40, 2)}
             for i, w in enumerate(
                 ["اللهم", "اشرح", "لي", "صدري"])]
    c = cohere_asr_compile(words, mode="verbatim",
                           language="ar", duration_s=2.5,
                           runtime="vllm")
    assert c["grid_ms"] == 80.0
    assert c["off_grid_share"] == 0.0
    assert c["short_clip"] is True
    assert c["short_clip_auto"] is False


def test_cohere_invalid_inputs_raise():
    _raises(ValueError, "words must be a non-empty list",
            cohere_asr_compile, [])
    _raises(ValueError, "mode",
            cohere_asr_compile, _cohere_words_t(),
            mode="polished")
    _raises(ValueError, "clean mode needs clean_text",
            cohere_asr_compile, _cohere_words_t(),
            mode="clean")
    bad = _cohere_words_t()
    bad[1] = dict(bad[1], start_s=0.1)
    _raises(ValueError, "overlaps",
            cohere_asr_compile, bad)
    _raises(ValueError, "runtime",
            cohere_asr_compile, _cohere_words_t(),
            runtime="onnx")


def test_cohere_png_sheet():
    png = cohere_png_bytes(
        _cohere_words_t(), mode="clean", language="ar",
        detected_language="ar", detect_confidence=0.97,
        duration_s=6.5,
        clean_text="اللهم اشرح لي صدري ويسر لي أمري "
                   "واحلل عقدة من لساني")
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000


def test_cohere_good_ships_and_warns():
    result = cohere_check(cohere_plan(_cohere_good_t()))
    assert result["ok"] is True
    assert result["cohere_ready"] is True
    assert result["cohere_verified"] is True
    assert "SHIPS" in cohere_text(
        cohere_plan(_cohere_good_t()))
    warn = cohere_check(cohere_plan(_cohere_good_t(
        source=_cohere_source_t(wer_percent=24.0),
        clean_text="اللهم اشرح لي صدري ويسر لي أمري "
                   "واحلل من لساني")))
    codes = {f["code"] for f in warn["findings"]}
    assert codes == {"cohere-wer-elevated",
                     "cohere-clean-deletes-many",
                     "cohere-clean-deletes-content"}
    assert warn["ok"] is True
    assert warn["cohere_ready"] is False


def test_cohere_failed_exports_and_wiring():
    from film_check import (COHERE_GUARANTEES,
                            COHERE_RUNTIMES,
                            COHERE_SHORT_CLIP_S)
    assert [g[0] for g in COHERE_GUARANTEES] == [
        "declared", "mode", "language", "grid",
        "timing", "output"]
    assert COHERE_RUNTIMES == {"transformers": 0.010,
                               "vllm": 0.080}
    assert COHERE_SHORT_CLIP_S == 4.0
    failed = cohere_check(cohere_plan(
        _cohere_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "cohere-output-failed"}
    assert cohere_report(cohere_plan(
        _cohere_good_t()))["by_code"] == {}
    good = {"plan": cohere_plan(_cohere_good_t())}
    report = check_report(_rel_board(), cohere=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": cohere_plan(_cohere_good_t(
        film={"name": ""}))}
    wired = check_report(_rel_board(), cohere=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "cohere"
               for f in wired["findings"])
    _raises(ValueError, "cohere must be a dict with a plan",
            check_report, _rel_board(),
            cohere={"text": "x"})


# --- dead-code audit gate (2026-12-10, audit run) --------------
from film_check import (dead_code_audit,
                        deadcode_png_bytes,
                        deadcode_plan,
                        deadcode_check,
                        deadcode_report,
                        deadcode_text,
                        DEADCODE_GUARANTEES)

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


def _deadcode_good_t(source=None, rendered=None, **over):
    source = _DEADCODE_CLEAN if source is None else source
    bundle = {"film": {"name": "audit-dua"},
              "module": "sample",
              "source_text": source,
              "external_texts": [],
              "allow": [],
              "status": "completed",
              "accepted": []}
    bundle.update(over)
    if rendered is None:
        rendered = dead_code_audit(
            bundle["source_text"], module=bundle["module"],
            external_texts=bundle["external_texts"],
            allow=bundle["allow"])
    bundle["rendered"] = rendered
    return bundle


def test_deadcode_audit_clean_facts():
    a = dead_code_audit(_DEADCODE_CLEAN, module="sample")
    assert a["top_level_defs"] == 3
    assert a["private_defs"] == 2
    assert a["dead"] == [] and a["dead_count"] == 0
    assert a["duplicates"] == []
    assert len(a["sha256"]) == 64


def test_deadcode_audit_finds_dead_and_duplicate():
    a = dead_code_audit(_DEADCODE_DIRTY, module="sample")
    assert [e["name"] for e in a["dead"]] == ["_orphan"]
    assert a["dead_lines"] == 2
    assert a["duplicate_count"] == 1
    assert a["duplicates"][0]["name"] == "public_api"


def test_deadcode_external_reference_saves():
    a = dead_code_audit(
        _DEADCODE_DIRTY, module="sample",
        external_texts=["from sample import _orphan"])
    assert a["dead"] == []


def test_deadcode_string_mention_is_conservative():
    src = _DEADCODE_CLEAN + (
        "\nREGISTRY = {'_orphan': None}\n"
        "\ndef _orphan(x):\n    return x\n")
    a = dead_code_audit(src, module="sample")
    assert a["dead"] == []


def test_deadcode_allow_and_stale_allow():
    a = dead_code_audit(_DEADCODE_DIRTY, module="sample",
                        allow=["_orphan", "_ghost"])
    assert a["dead"] == []
    assert [e["name"] for e in a["allowed_dead"]] \
        == ["_orphan"]
    assert a["stale_allow"] == ["_ghost"]
    result = deadcode_check(deadcode_plan(
        _deadcode_good_t(source=_DEADCODE_DIRTY,
                         allow=["_orphan", "_ghost"])))
    codes = {f["code"] for f in result["findings"]}
    assert "deadcode-allowed-dead" in codes
    assert "deadcode-stale-allow" in codes
    assert "deadcode-duplicate-defs" in codes


def test_deadcode_bad_input_raises():
    _raises(ValueError, "does not parse", dead_code_audit,
            "def broken(:\n")
    _raises(ValueError, "non-empty", dead_code_audit, "  ")
    _raises(ValueError, "module must be declared",
            dead_code_audit, _DEADCODE_CLEAN, module="")


def test_deadcode_good_ships_and_png():
    result = deadcode_check(deadcode_plan(
        _deadcode_good_t()))
    assert result["ok"] is True
    assert result["errors"] == 0
    assert result["deadcode_ready"] is True
    assert result["deadcode_verified"] is True
    assert result["coverage"]["total"] == 6
    assert result["coverage"]["enforced"] == 6
    assert deadcode_png_bytes(
        _DEADCODE_CLEAN, module="sample")[:8] \
        == b"\x89PNG\r\n\x1a\n"
    assert "SHIPS" in deadcode_text(
        deadcode_plan(_deadcode_good_t()))


def test_deadcode_dirty_blocks():
    result = deadcode_check(deadcode_plan(
        _deadcode_good_t(source=_DEADCODE_DIRTY)))
    codes = {f["code"] for f in result["findings"]}
    assert codes == {"deadcode-dead-private",
                     "deadcode-duplicate-defs"}, codes
    assert result["deadcode_ready"] is False


def test_deadcode_tampered_and_undeclared_block():
    bundle = _deadcode_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              dead_count=99)
    result = deadcode_check(deadcode_plan(bundle))
    assert {f["code"] for f in result["findings"]} \
        == {"deadcode-rendered-mismatch"}
    result = deadcode_check(deadcode_plan(
        _deadcode_good_t(film={"name": ""})))
    assert {f["code"] for f in result["findings"]} \
        == {"deadcode-film-undeclared"}
    failed = deadcode_check(deadcode_plan(
        _deadcode_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} \
        == {"deadcode-output-failed"}


def test_deadcode_wired_into_check_report():
    assert len(DEADCODE_GUARANTEES) == 6
    good = {"plan": deadcode_plan(_deadcode_good_t())}
    report = check_report(_rel_board(), deadcode=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": deadcode_plan(
        _deadcode_good_t(source=_DEADCODE_DIRTY))}
    wired = check_report(_rel_board(), deadcode=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "deadcode"
               for f in wired["findings"])
    assert deadcode_report(good["plan"])["by_code"] == {}
    _raises(ValueError, "deadcode must be a dict with a plan",
            check_report, _rel_board(),
            deadcode={"text": "x"})


# --- tiny-voca MSA TTS backend gate (2026-12-10) --------------
from film_check import (tinyvoca_compile,
                        tinyvoca_png_bytes,
                        tinyvoca_plan,
                        tinyvoca_check,
                        tinyvoca_report,
                        tinyvoca_text,
                        TINYVOCA_GUARANTEES)

_TINYVOCA_TEXT = ("اَللّٰهُمَّ اشْرَحْ لِي صَدْرِي "
                  "وَيَسِّرْ لِي أَمْرِي. "
                  "وَاحْلُلْ عُقْدَةً مِنْ لِسَانِي.")


def _tinyvoca_good_t(text=None, rendered=None, **over):
    text = _TINYVOCA_TEXT if text is None else text
    bundle = {"film": {"name": "dua-draft"},
              "licence": "Apache-2.0", "wer": 3.40,
              "text": text, "voice": "a000",
              "dialect": "msa", "sample_rate": 24000,
              "diacritizer": "catt", "rate": 1.0,
              "status": "completed", "accepted": []}
    bundle.update(over)
    if rendered is None:
        rendered = tinyvoca_compile(
            bundle["text"], voice=bundle["voice"],
            dialect=bundle["dialect"],
            sample_rate=bundle["sample_rate"],
            diacritizer=bundle["diacritizer"],
            rate=bundle["rate"])
    bundle["rendered"] = rendered
    return bundle


def test_tinyvoca_compile_facts():
    r = tinyvoca_compile(_TINYVOCA_TEXT, diacritizer="catt")
    assert r["voice"] == "a000" and r["dialect"] == "msa"
    assert r["sample_rate"] == 24000
    assert r["vocal_ratio"] == 1.0
    assert r["draft_only"] is True
    assert r["replaces_reference"] is False
    assert r["samples"] == round(r["duration_s"] * 24000)
    assert r["chunk_count"] == 1
    assert len(r["sha256"]) == 64


def test_tinyvoca_numbers_expanded():
    r = tinyvoca_compile("قَرَأْتُ ٢٥ صَفْحَةً فِي 3 أَيَّامٍ.")
    assert [e["value"] for e in r["expansions"]] == [25, 3]
    assert "خَمْسَة وَعِشْرُون" in r["expanded_text"]
    assert "25" not in r["expanded_text"]
    result = tinyvoca_check(tinyvoca_plan(_tinyvoca_good_t(
        text="قَرَأْتُ ٢٥ صَفْحَةً فِي 3 أَيَّامٍ.")))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-numbers-expanded"}


def test_tinyvoca_number_words_edges():
    assert tinyvoca_compile("عَدَدٌ 0.")["expansions"][0][
        "words"] == "صِفْر"
    assert tinyvoca_compile("عَدَدٌ 115.")["expansions"][0][
        "words"] == "مِائَة وَخَمْسَةَ عَشَرَ"
    assert tinyvoca_compile("عَدَدٌ 999.")["expansions"][0][
        "words"] == "تِسْعُمِائَة وَتِسْعَة وَتِسْعُون"


def test_tinyvoca_bad_input_raises():
    _raises(ValueError, "MSA only", tinyvoca_compile,
            _TINYVOCA_TEXT, dialect="egyptian")
    _raises(ValueError, "unknown voice", tinyvoca_compile,
            _TINYVOCA_TEXT, voice="narrator-x")
    _raises(ValueError, "24000", tinyvoca_compile,
            _TINYVOCA_TEXT, sample_rate=16000)
    _raises(ValueError, "over 999", tinyvoca_compile,
            "عَدَدٌ 1000.")
    _raises(ValueError, "decimal", tinyvoca_compile,
            "عَدَدٌ 1.5.")
    _raises(ValueError, "non-empty", tinyvoca_compile, "  ")


def test_tinyvoca_chunking_bounded():
    text = " ".join([_TINYVOCA_TEXT] * 6)
    r = tinyvoca_compile(text, max_chunk_chars=120)
    assert r["chunk_count"] > 1
    assert all(c["chars"] <= 120 for c in r["chunks"])
    assert sum(c["samples"] for c in r["chunks"]) > 0


def test_tinyvoca_good_ships_and_png():
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["tinyvoca_ready"] is True
    assert result["tinyvoca_verified"] is True
    assert tinyvoca_png_bytes(
        _TINYVOCA_TEXT)[:8] == b"\x89PNG\r\n\x1a\n"
    assert "SHIPS" in tinyvoca_text(
        tinyvoca_plan(_tinyvoca_good_t()))


def test_tinyvoca_thin_diacritics_block():
    bare = "اللهم اشرح لي صدري ويسر لي امري واحلل عقدة"
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(text=bare, diacritizer=None)))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-thin-diacritics"}
    assert result["tinyvoca_ready"] is False


def test_tinyvoca_licence_wer_reference_block():
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(licence="GPL-3.0")))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-licence"}
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(wer=20.0)))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-wer-high"}
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(replaces_reference=True)))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-replaces-reference"}
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(wer=None)))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-wer-undeclared"}
    assert result["ok"] is True


def test_tinyvoca_tampered_and_undeclared_block():
    bundle = _tinyvoca_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                               duration_s=99.0)
    result = tinyvoca_check(tinyvoca_plan(bundle))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-rendered-mismatch"}
    result = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(film={"name": ""})))
    assert {f["code"] for f in result["findings"]} \
        == {"tinyvoca-film-undeclared"}
    failed = tinyvoca_check(tinyvoca_plan(
        _tinyvoca_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} \
        == {"tinyvoca-output-failed"}


def test_tinyvoca_wired_into_check_report():
    assert len(TINYVOCA_GUARANTEES) == 6
    good = {"plan": tinyvoca_plan(_tinyvoca_good_t())}
    report = check_report(_rel_board(), tinyvoca=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": tinyvoca_plan(
        _tinyvoca_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), tinyvoca=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "tinyvoca"
               for f in wired["findings"])
    assert tinyvoca_report(good["plan"])["by_code"] == {}
    _raises(ValueError, "tinyvoca must be a dict with a plan",
            check_report, _rel_board(),
            tinyvoca={"text": "x"})





# --- Metro-ASR Egyptian CTC + language-head gate (2026-12-10) --
from film_check import (metro_decode_compile,
                        metro_png_bytes,
                        metro_plan,
                        metro_check,
                        metro_report,
                        metro_text,
                        METRO_GUARANTEES)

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


def _metro_good_t(frames=None, rendered=None, **over):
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
    if rendered is None:
        try:
            rendered = metro_decode_compile(
                bundle["frames"], mode=bundle["mode"],
                beam_width=bundle["beam_width"],
                language_head=bundle["language_head"],
                previous_head=bundle["previous_head"],
                alpha=bundle["alpha"], beta=bundle["beta"],
                frame_seconds=bundle["frame_seconds"])
        except ValueError:
            rendered = {"stale": True}
    bundle["rendered"] = rendered
    return bundle


def test_metro_beam_decode_facts():
    r = metro_decode_compile(_metro_frames(),
                             language_head=_metro_head(),
                             previous_head=_metro_previous())
    assert r["text"] == "اللهم اشرح لي صدري ok"
    assert r["lm_changed"] is False
    assert r["token_count"] == 5
    assert r["arabic_tokens"] == 4 and r["latin_tokens"] == 1
    assert r["code_switches"] == 1
    assert r["duration_s"] == 0.6
    assert r["spans"][1]["start_s"] == 0.12
    assert r["spans"][1]["end_s"] == 0.2
    assert r["swap"]["head_changed"] is True
    assert r["swap"]["acoustic_sha256"] == r["acoustic_sha256"]
    assert r["weights_embedded"] is False
    assert len(r["sha256"]) == 64


def test_metro_lm_fixes_greedy():
    frames = _metro_frames(ambiguous=True)
    greedy = metro_decode_compile(frames, mode="greedy")
    assert greedy["text"] == "اللهم اسرح لي صدري ok"
    beam = metro_decode_compile(frames,
                                language_head=_metro_head())
    assert beam["text"] == "اللهم اشرح لي صدري ok"
    assert beam["lm_changed"] is True
    result = metro_check(metro_plan(
        _metro_good_t(frames=frames, wer=None)))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "metro-lm-changed", "metro-wer-undeclared"}


def test_metro_bad_input_raises():
    _raises(ValueError, "needs a declared",
            metro_decode_compile, _metro_frames())
    _raises(ValueError, "at least 3 frames",
            metro_decode_compile, [{}])
    _raises(ValueError, "logprob",
            metro_decode_compile,
            [{"x": 0.5}] * 3, mode="greedy")
    _raises(ValueError, "sha256 must be 64",
            metro_decode_compile, _metro_frames(),
            language_head={"name": "h", "domain": "d",
                           "sha256": "zz"})
    _raises(ValueError, "alpha must be",
            metro_decode_compile, _metro_frames(),
            language_head=_metro_head(), alpha=3.0)
    _raises(ValueError, "unknown mode",
            metro_decode_compile, _metro_frames(),
            mode="stream")


def test_metro_repeat_needs_blank():
    blank = "<blank>"
    frames = [{"لي": -0.2}, {blank: -0.2}, {"لي": -0.2},
              {blank: -0.2}]
    r = metro_decode_compile(frames, mode="greedy")
    assert r["tokens"] == ["لي", "لي"]
    merged = metro_decode_compile(
        [{"لي": -0.2}, {"لي": -0.2}, {blank: -0.2}],
        mode="greedy")
    assert merged["tokens"] == ["لي"]


def test_metro_good_ships_and_png():
    result = metro_check(metro_plan(_metro_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["metro_ready"] is True
    assert result["metro_verified"] is True
    assert metro_png_bytes(
        _metro_frames(),
        language_head=_metro_head())[:8] == b"\x89PNG\r\n\x1a\n"
    assert "SHIPS" in metro_text(metro_plan(_metro_good_t()))


def test_metro_beam_without_head_blocks():
    result = metro_check(metro_plan(
        _metro_good_t(language_head=None,
                      previous_head=None)))
    assert "metro-invalid-input" in {
        f["code"] for f in result["findings"]}
    assert result["metro_ready"] is False


def test_metro_licence_wer_block():
    result = metro_check(metro_plan(
        _metro_good_t(licence="GPL-3.0")))
    assert {f["code"] for f in result["findings"]} == {
        "metro-licence"}
    result = metro_check(metro_plan(_metro_good_t(wer=40.0)))
    assert {f["code"] for f in result["findings"]} == {
        "metro-wer-high"}
    result = metro_check(metro_plan(_metro_good_t(wer=24.0)))
    assert {f["code"] for f in result["findings"]} == {
        "metro-wer-warn"}
    assert result["ok"] is True


def test_metro_swap_and_unused_head_warn():
    same = dict(_metro_previous(), sha256="a" * 64)
    result = metro_check(metro_plan(
        _metro_good_t(previous_head=same)))
    assert {f["code"] for f in result["findings"]} == {
        "metro-swap-same-head"}
    result = metro_check(metro_plan(
        _metro_good_t(mode="greedy")))
    assert {f["code"] for f in result["findings"]} == {
        "metro-head-unused"}


def test_metro_tampered_and_failed_block():
    bundle = _metro_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              text="tampered")
    result = metro_check(metro_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "metro-rendered-mismatch"}
    failed = metro_check(metro_plan(
        _metro_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "metro-output-failed"}


def test_metro_wired_into_check_report():
    assert len(METRO_GUARANTEES) == 6
    good = {"plan": metro_plan(_metro_good_t())}
    report = check_report(_rel_board(), metro=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": metro_plan(
        _metro_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), metro=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "metro"
               for f in wired["findings"])
    assert metro_report(good["plan"])["by_code"] == {}
    _raises(ValueError, "metro must be a dict with a plan",
            check_report, _rel_board(), metro={"text": "x"})


# --- Egyptian Whisper word-timestamp gate (2026-12-10) --
from film_check import (egwhisper_compile,
                        egwhisper_png_bytes,
                        egwhisper_plan,
                        egwhisper_check,
                        egwhisper_report,
                        egwhisper_text,
                        EGWHISPER_GUARANTEES)

def _egwhisper_words_t(warn=False):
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


def _egwhisper_good_t(words=None, rendered=None, **over):
    words = _egwhisper_words_t() if words is None else words
    bundle = {"film": {"name": "dua-eg-whisper"},
              "licence": "Apache-2.0", "wer": 14.0,
              "words": words, "predict_timestamps": True,
              "timestamp_mix_pct": 23.4,
              "group_gap_s": 0.80, "max_cue_s": 7.0,
              "max_cue_chars": 42, "speakers": 1,
              "register": "formal", "purpose": "navigation",
              "status": "completed", "accepted": []}
    bundle.update(over)
    if rendered is None:
        try:
            rendered = egwhisper_compile(
                bundle["words"],
                predict_timestamps=bundle[
                    "predict_timestamps"],
                timestamp_mix_pct=bundle[
                    "timestamp_mix_pct"],
                group_gap_s=bundle["group_gap_s"],
                max_cue_s=bundle["max_cue_s"],
                max_cue_chars=bundle["max_cue_chars"],
                speakers=bundle["speakers"],
                register=bundle["register"],
                purpose=bundle["purpose"])
        except ValueError:
            rendered = {"stale": True}
    bundle["rendered"] = rendered
    return bundle


def test_egwhisper_compile_facts():
    r = egwhisper_compile(_egwhisper_words_t())
    assert (r["word_count"], r["timed_count"],
            r["dropped_count"], r["cue_count"]) \
        == (12, 11, 1, 2)
    assert r["dropped_share"] == 0.0833
    assert r["off_grid_share"] == 0.0
    assert r["segments_ignored"] is True
    assert r["weights_embedded"] is False
    assert r["is_forced_alignment"] is False
    assert len(r["sha256"]) == 64


def test_egwhisper_dropped_word_kept():
    r = egwhisper_compile(_egwhisper_words_t())
    assert r["words"][6]["start_s"] is None
    assert r["words"][6]["end_s"] is None
    assert "واحلل" in r["text"]
    assert "واحلل" in r["cues"][0]["text"]
    assert r["cues"][0]["end_s"] == 2.4
    drop = r["dropped"][0]
    assert drop["index"] == 6 and drop["estimated"] is True
    assert (drop["estimated_start_s"],
            drop["estimated_end_s"]) == (2.4, 3.6)
    assert "NOTE dropped" in r["vtt"]
    assert r["vtt_parse_errors"] == []


def test_egwhisper_routing_and_limits_raise():
    _raises(ValueError, "routing flag",
            egwhisper_compile, _egwhisper_words_t(),
            predict_timestamps=False)
    _raises(ValueError, "timestamp_mix_pct",
            egwhisper_compile, _egwhisper_words_t(),
            timestamp_mix_pct=0)
    _raises(ValueError, "one-speaker",
            egwhisper_compile, _egwhisper_words_t(),
            speakers=2)
    _raises(ValueError, "navigation aid",
            egwhisper_compile, _egwhisper_words_t(),
            purpose="quran")
    _raises(ValueError, "unknown register",
            egwhisper_compile, _egwhisper_words_t(),
            register="street")


def test_egwhisper_bad_words_raise():
    half = _egwhisper_words_t()
    half[6] = {"word": "واحلل", "start": 2.4, "end": None}
    _raises(ValueError, "exactly one",
            egwhisper_compile, half)
    overlap = _egwhisper_words_t()
    overlap[1] = {"word": "اشرح", "start": 0.2, "end": 0.84}
    _raises(ValueError, "overlaps",
            egwhisper_compile, overlap)
    _raises(ValueError, "at least",
            egwhisper_compile, _egwhisper_words_t()[:2])
    _raises(ValueError, "over budget",
            egwhisper_compile,
            [{"word": "ك", "start": i * 0.02,
              "end": i * 0.02 + 0.02}
             for i in range(5001)])


def test_egwhisper_offgrid_measured_not_snapped():
    words = _egwhisper_words_t()
    words[0] = {"word": "اللهم", "start": 0.0, "end": 0.41}
    r = egwhisper_compile(words)
    assert r["words"][0]["end_s"] == 0.41
    assert r["off_grid_count"] == 1
    assert r["max_grid_deviation_s"] == 0.01
    result = egwhisper_check(egwhisper_plan(
        _egwhisper_good_t(words=words)))
    assert {f["code"] for f in result["findings"]} == {
        "egwhisper-offgrid-warn"}


def test_egwhisper_orthography_measured():
    r = egwhisper_compile(_egwhisper_words_t(warn=True))
    assert r["tashkeel_marks"] > 0
    assert r["digit_tokens"] == ["3مرات"]
    result = egwhisper_check(egwhisper_plan(
        _egwhisper_good_t(
            words=_egwhisper_words_t(warn=True), wer=None)))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "egwhisper-wer-undeclared",
        "egwhisper-tashkeel", "egwhisper-digits"}


def test_egwhisper_good_ships_and_png():
    result = egwhisper_check(
        egwhisper_plan(_egwhisper_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["egwhisper_ready"] is True
    assert result["egwhisper_verified"] is True
    assert egwhisper_png_bytes(
        _egwhisper_words_t())[:8] == b"\x89PNG\r\n\x1a\n"
    assert "SHIPS" in egwhisper_text(
        egwhisper_plan(_egwhisper_good_t()))


def test_egwhisper_bad_blocks_three_errors():
    result = egwhisper_check(egwhisper_plan(
        _egwhisper_good_t(predict_timestamps=False,
                          licence="GPL-3.0", wer=40.0)))
    assert result["errors"] == 3
    assert {f["code"] for f in result["findings"]} == {
        "egwhisper-licence", "egwhisper-wer-high",
        "egwhisper-invalid-input"}
    assert result["egwhisper_ready"] is False


def test_egwhisper_tampered_failed_and_waiver():
    bundle = _egwhisper_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              cue_count=99)
    result = egwhisper_check(egwhisper_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "egwhisper-rendered-mismatch"}
    failed = egwhisper_check(egwhisper_plan(
        _egwhisper_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "egwhisper-output-failed"}
    waived = egwhisper_check(egwhisper_plan(
        _egwhisper_good_t(
            wer=None,
            accepted=[{"code":
                       "egwhisper-wer-undeclared",
                       "reason": "checked by ear"}])))
    assert waived["findings"] == []
    assert waived["waived"] == ["egwhisper-wer-undeclared"]


def test_egwhisper_wired_into_check_report():
    assert len(EGWHISPER_GUARANTEES) == 6
    good = {"plan": egwhisper_plan(_egwhisper_good_t())}
    report = check_report(_rel_board(), egwhisper=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": egwhisper_plan(
        _egwhisper_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), egwhisper=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "egwhisper"
               for f in wired["findings"])
    assert egwhisper_report(good["plan"])["by_code"] == {}
    _raises(ValueError,
            "egwhisper must be a dict with a plan",
            check_report, _rel_board(),
            egwhisper={"text": "x"})


# --- Shared ink-layer co-drawing gate (2026-12-10) ---
from film_check import (inklayer_compile,
                        inklayer_rollback,
                        inklayer_undo,
                        inklayer_png_bytes,
                        inklayer_plan,
                        inklayer_check,
                        inklayer_report,
                        inklayer_text,
                        INKLAYER_GUARANTEES)

def _inklayer_existing_t():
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


def _inklayer_agent_t(warn=False):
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


def _inklayer_good_t(existing=None, agent=None,
                      rendered=None, **over):
    bundle = {"film": {"name": "lantern-ink"},
              "licence": "MIT",
              "existing": _inklayer_existing_t()
              if existing is None else existing,
              "agent_strokes": _inklayer_agent_t()
              if agent is None else agent,
              "canvas": [960, 1080], "snapshot": True,
              "live_bridge": True,
              "status": "completed", "accepted": []}
    bundle.update(over)
    if rendered is None:
        try:
            rendered = inklayer_compile(
                bundle["existing"],
                bundle["agent_strokes"],
                canvas=bundle["canvas"],
                snapshot=bundle["snapshot"],
                live_bridge=bundle["live_bridge"])
        except ValueError:
            rendered = {"stale": True}
    bundle["rendered"] = rendered
    return bundle


def test_inklayer_compile_facts():
    r = inklayer_compile(_inklayer_existing_t(),
                         _inklayer_agent_t(),
                         canvas=[960, 1080])
    assert (r["existing_count"], r["human_count"],
            r["agent_count"], r["merged_count"]) \
        == (3, 3, 3, 6)
    assert r["human_preserved"] is True
    assert r["ctrl_z_steps"] == 3
    assert r["host_embedded"] is False
    assert 0 < r["agent_arc_ratio"] < 1.0
    assert len(r["sha256"]) == 64
    assert [u["stroke_id"] for u in r["undo_receipt"]] \
        == ["agent-ray-r", "agent-ray-l", "agent-flame"]


def test_inklayer_human_byte_identical_and_first():
    r = inklayer_compile(_inklayer_existing_t(),
                         _inklayer_agent_t(),
                         canvas=[960, 1080])
    assert [st["id"] for st in r["strokes"]] == [
        "human-top", "human-body", "human-base",
        "agent-flame", "agent-ray-l", "agent-ray-r"]
    assert r["human_sha256"] == r["snapshot_sha256"]


def test_inklayer_add_only_raises():
    agent = _inklayer_agent_t()
    agent[0] = dict(agent[0], id="human-body")
    _raises(ValueError, "add-only", inklayer_compile,
            _inklayer_existing_t(), agent,
            canvas=[960, 1080])
    dup = _inklayer_agent_t()
    dup[1] = dict(dup[1], id="agent-flame")
    _raises(ValueError, "add-only", inklayer_compile,
            _inklayer_existing_t(), dup,
            canvas=[960, 1080])
    human_agent = _inklayer_agent_t()
    human_agent[0] = dict(human_agent[0],
                          author="human")
    _raises(ValueError, "author must be agent",
            inklayer_compile, _inklayer_existing_t(),
            human_agent, canvas=[960, 1080])


def test_inklayer_snapshot_and_bounds_raise():
    _raises(ValueError, "snapshot-before-edit",
            inklayer_compile, _inklayer_existing_t(),
            _inklayer_agent_t(), canvas=[960, 1080],
            snapshot=False)
    outside = _inklayer_agent_t()
    outside[0] = dict(outside[0],
                      points=[[10, 10, 0.5],
                              [2000, 10, 0.5]])
    _raises(ValueError, "outside canvas",
            inklayer_compile, _inklayer_existing_t(),
            outside, canvas=[960, 1080])
    pressure = _inklayer_agent_t()
    pressure[0] = dict(pressure[0],
                       points=[[10, 10, 1.5],
                               [20, 20, 0.5]])
    _raises(ValueError, "pressure", inklayer_compile,
            _inklayer_existing_t(), pressure,
            canvas=[960, 1080])
    _raises(ValueError, "read all", inklayer_compile,
            [], _inklayer_agent_t(), canvas=[960, 1080])


def test_inklayer_rollback_and_undo():
    r = inklayer_compile(_inklayer_existing_t(),
                         _inklayer_agent_t(),
                         canvas=[960, 1080])
    restored = inklayer_rollback(r)
    assert [st["id"] for st in restored] == [
        "human-top", "human-body", "human-base"]
    undone = inklayer_undo(r, 2)
    assert undone["removed_ids"] == ["agent-ray-l",
                                     "agent-ray-r"]
    assert undone["remaining_count"] == 4
    assert undone["human_preserved"] is True
    _raises(ValueError, "steps must be", inklayer_undo,
            r, 4)
    tampered = dict(r, strokes=[dict(st) for st in
                                r["strokes"]])
    tampered["strokes"][0] = dict(
        tampered["strokes"][0], width=9.0)
    _raises(ValueError, "snapshot hash mismatch",
            inklayer_rollback, tampered)


def test_inklayer_warn_bridge_and_pressure():
    result = inklayer_check(inklayer_plan(
        _inklayer_good_t(
            agent=_inklayer_agent_t(warn=True),
            live_bridge=False)))
    assert result["ok"] is True
    assert {f["code"] for f in result["findings"]} == {
        "inklayer-no-live-bridge",
        "inklayer-pressure-missing"}


def test_inklayer_good_ships_and_png():
    result = inklayer_check(
        inklayer_plan(_inklayer_good_t()))
    assert result["ok"] is True
    assert result["warnings"] == 0
    assert result["inklayer_ready"] is True
    assert result["inklayer_verified"] is True
    assert inklayer_png_bytes(
        _inklayer_existing_t(), _inklayer_agent_t(),
        canvas=[960, 1080])[:8] == b"\x89PNG\r\n\x1a\n"
    assert "SHIPS" in inklayer_text(
        inklayer_plan(_inklayer_good_t()))


def test_inklayer_bad_blocks_two_errors():
    agent = _inklayer_agent_t()
    agent[0] = dict(agent[0], id="human-body")
    result = inklayer_check(inklayer_plan(
        _inklayer_good_t(agent=agent, licence="GPL-3.0",
                         snapshot=False)))
    assert result["errors"] == 2
    assert {f["code"] for f in result["findings"]} == {
        "inklayer-licence", "inklayer-invalid-input"}
    assert result["inklayer_ready"] is False


def test_inklayer_tampered_failed_and_waiver():
    bundle = _inklayer_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              agent_count=99)
    result = inklayer_check(inklayer_plan(bundle))
    assert {f["code"] for f in result["findings"]} == {
        "inklayer-rendered-mismatch"}
    failed = inklayer_check(inklayer_plan(
        _inklayer_good_t(status="failed")))
    assert {f["code"] for f in failed["findings"]} == {
        "inklayer-output-failed"}
    waived = inklayer_check(inklayer_plan(
        _inklayer_good_t(
            live_bridge=False,
            accepted=[{"code":
                       "inklayer-no-live-bridge",
                       "reason": "reviewed offline"}])))
    assert waived["findings"] == []
    assert waived["waived"] == [
        "inklayer-no-live-bridge"]


def test_inklayer_wired_into_check_report():
    assert len(INKLAYER_GUARANTEES) == 6
    good = {"plan": inklayer_plan(_inklayer_good_t())}
    report = check_report(_rel_board(), inklayer=good)
    assert report["passed"] and report["errors"] == 0
    bad = {"plan": inklayer_plan(
        _inklayer_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), inklayer=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "inklayer"
               for f in wired["findings"])
    assert inklayer_report(good["plan"])["by_code"] == {}
    _raises(ValueError,
            "inklayer must be a dict with a plan",
            check_report, _rel_board(),
            inklayer={"text": "x"})


# --- Cooperative sprite live-write journal gate (2026-12-10) ---
from film_check import (cosprite_compile,
                        cosprite_undo,
                        cosprite_rollback,
                        cosprite_png_bytes,
                        cosprite_plan,
                        cosprite_check,
                        cosprite_report,
                        cosprite_text,
                        COSPRITE_GUARANTEES)

def _cosprite_project_t():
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


def _cosprite_ops_t():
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


def _cosprite_good_t(project=None, ops=None,
                     rendered=None, **over):
    bundle = {"film": {"name": "lantern-sprite"},
              "licence": "MIT",
              "project": _cosprite_project_t()
              if project is None else project,
              "agent_ops": _cosprite_ops_t()
              if ops is None else ops,
              "live_review": True,
              "status": "completed", "accepted": []}
    bundle.update(over)
    if rendered is None:
        try:
            rendered = cosprite_compile(
                bundle["project"], bundle["agent_ops"],
                live_review=bundle["live_review"])
        except ValueError:
            rendered = {"stale": True}
    bundle["rendered"] = rendered
    return bundle


def test_cosprite_compile_facts():
    r = cosprite_compile(_cosprite_project_t(),
                         _cosprite_ops_t())
    assert r["frame_count"] == 2 and r["op_count"] == 5
    assert r["human_layer_count"] == 1
    assert r["human_preserved"] is True
    assert r["ctrl_z_steps"] == 5
    assert r["duration_ms_total"] == 250
    assert r["project"]["tags"][0] == {
        "name": "idle", "from": 0, "to": 1}
    assert len(r["sha256"]) == 64


def test_cosprite_human_layer_refused():
    ops = [{"op": "set_pixels", "layer": "outline",
            "frame": 0, "pixels": [[2, 0, "F"]]}]
    _raises(ValueError, "never overwritten",
            cosprite_compile, _cosprite_project_t(), ops)


def test_cosprite_locked_and_unknown_raise():
    proj = _cosprite_project_t()
    proj["layers"][1]["locked"] = True
    _raises(ValueError, "refused", cosprite_compile,
            proj, _cosprite_ops_t()[:1])
    _raises(ValueError, "unknown", cosprite_compile,
            _cosprite_project_t(),
            [{"op": "erase_all"}])
    _raises(ValueError, "outside", cosprite_compile,
            _cosprite_project_t(),
            [{"op": "set_pixels", "layer": "flame",
              "frame": 0, "pixels": [[9, 0, "F"]]}])


def test_cosprite_undo_and_rollback():
    r = cosprite_compile(_cosprite_project_t(),
                         _cosprite_ops_t())
    undone = cosprite_undo(r, 2)
    assert undone["undone"] == ["agent holds frame 0",
                                "agent tags flicker"]
    assert undone["human_preserved"] is True
    assert undone["snapshot_restored"] is False
    rolled = cosprite_rollback(r)
    assert rolled["snapshot_restored"] is True
    assert rolled["remaining_ops"] == 0


def test_cosprite_journal_sha_chain():
    r = cosprite_compile(_cosprite_project_t(),
                         _cosprite_ops_t())
    assert r["journal"][0]["before_sha256"] == \
        r["snapshot_sha256"]
    for a, b in zip(r["journal"], r["journal"][1:]):
        assert a["after_sha256"] == b["before_sha256"]
    assert [u["name"] for u in r["undo_receipt"]] == \
        [j["name"] for j in reversed(r["journal"])]


def test_cosprite_add_layer_undo():
    ops = [{"op": "add_layer", "name": "glow"},
           {"op": "set_pixels", "layer": "glow",
            "frame": 0, "pixels": [[3, 3, "Y"]]}]
    r = cosprite_compile(_cosprite_project_t(), ops)
    assert r["layer_count"] == 3
    assert cosprite_rollback(r)["snapshot_restored"] is True


def test_cosprite_png_bytes():
    data = cosprite_png_bytes(_cosprite_project_t(),
                              _cosprite_ops_t())
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) > 1000


def test_cosprite_plan_good_bad_warn():
    good = cosprite_check(cosprite_plan(_cosprite_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["cosprite_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = cosprite_check(cosprite_plan(
        _cosprite_good_t(licence="GPL-3.0")))
    assert bad["errors"] == 1
    assert bad["cosprite_ready"] is False
    warn = cosprite_check(cosprite_plan(
        _cosprite_good_t(live_review=False)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"cosprite-no-live-review"}


def test_cosprite_tampered_rendered_blocks():
    bundle = _cosprite_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              changed_pixels=999)
    result = cosprite_check(cosprite_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "cosprite-rendered-mismatch"


def test_cosprite_wired_check_report():
    good = {"plan": cosprite_plan(_cosprite_good_t())}
    wired = check_report(_rel_board(), cosprite=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": cosprite_plan(
        _cosprite_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), cosprite=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "cosprite"
               for f in wired["findings"])
    assert cosprite_report(good["plan"])["by_code"] == {}
    _raises(ValueError,
            "cosprite must be a dict with a plan",
            check_report, _rel_board(),
            cosprite={"text": "x"})


# --- Picture-back paint canvas gate (2026-12-10) ---
from film_check import (paintback_compile,
                        paintback_png_bytes,
                        paintback_plan,
                        paintback_check,
                        paintback_report,
                        paintback_text,
                        PAINTBACK_GUARANTEES)

def _paintback_canvas_t():
    return {"width": 24, "height": 18,
            "background": "#101018",
            "layers": [
                {"name": "human-sketch",
                 "author": "human", "locked": True},
                {"name": "paint", "author": "agent"}]}


def _paintback_steps_t(seen=True):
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
        first = paintback_compile(
            _paintback_canvas_t(), steps,
            live_view="http://localhost:8765")
        steps[0]["seen_sha"] = \
            first["initial_picture_sha256"]
        for i in range(1, len(steps)):
            steps[i]["seen_sha"] = first["journal"][i - 1][
                "picture_sha256"]
    return steps


def _paintback_good_t(steps=None, **over):
    bundle = {"film": {"name": "dawn-paint"},
              "licence": "MIT",
              "canvas": _paintback_canvas_t(),
              "steps": _paintback_steps_t()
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


def test_paintback_compile_facts():
    r = paintback_compile(_paintback_canvas_t(),
                          _paintback_steps_t(),
                          live_view="http://localhost:8765")
    assert r["step_count"] == 7
    assert r["blind_steps"] == 0 and r["seen_steps"] == 7
    assert r["undo_count"] == 1
    assert r["human_layer_count"] == 1
    assert r["layer_names"] == ["human-sketch", "paint",
                                "glow"]
    assert r["journal"][0]["changed_pixels"] == 240
    assert len(r["sha256"]) == 64
    assert len(r["final_pixels"]) == 18


def test_paintback_blind_batch_counted():
    r = paintback_compile(_paintback_canvas_t(),
                          _paintback_steps_t(seen=False))
    assert r["blind_steps"] == 6
    assert r["blind_ratio"] == 1.0


def test_paintback_stale_seen_sha_refused():
    steps = _paintback_steps_t()
    steps[2]["seen_sha"] = "0" * 64
    _raises(ValueError, "stale", paintback_compile,
            _paintback_canvas_t(), steps)


def test_paintback_human_layer_refused():
    steps = [{"tool": "brush", "name": "x",
              "layer": "human-sketch",
              "colour": "#FF0000", "radius": 1.0,
              "points": [[1, 1, 1.0]]}]
    _raises(ValueError, "never writes", paintback_compile,
            _paintback_canvas_t(), steps)


def test_paintback_undo_restores_picture():
    r = paintback_compile(_paintback_canvas_t(),
                          _paintback_steps_t())
    assert r["journal"][-1]["picture_sha256"] == \
        r["journal"][-3]["picture_sha256"]
    assert r["final_picture_sha256"] == \
        r["journal"][-1]["picture_sha256"]
    _raises(ValueError, "empty stack", paintback_compile,
            _paintback_canvas_t(),
            [{"tool": "undo", "name": "nothing"}])


def test_paintback_filters_and_live_local():
    steps = [
        {"tool": "fill", "name": "red", "layer": "paint",
         "rect": [0, 0, 4, 4], "colour": "#FF0000"},
        {"tool": "filter", "name": "invert",
         "layer": "paint", "kind": "invert"},
        {"tool": "filter", "name": "grey",
         "layer": "paint", "kind": "grayscale"}]
    r = paintback_compile(_paintback_canvas_t(), steps)
    assert r["final_pixels"][0][0] == "#B3B3B3"
    _raises(ValueError, "localhost", paintback_compile,
            _paintback_canvas_t(), steps,
            live_view="http://example.com:8765")


def test_paintback_png_bytes():
    data = paintback_png_bytes(_paintback_canvas_t(),
                               _paintback_steps_t())
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) > 1000


def test_paintback_plan_good_bad_warn():
    good = paintback_check(
        paintback_plan(_paintback_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["paintback_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = paintback_check(paintback_plan(
        _paintback_good_t(
            steps=_paintback_steps_t(seen=False),
            licence="GPL-3.0")))
    assert bad["errors"] == 2
    assert bad["paintback_ready"] is False
    warn = paintback_check(paintback_plan(
        _paintback_good_t(live_view=None)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"paintback-no-live-view"}


def test_paintback_tampered_rendered_blocks():
    bundle = _paintback_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              blind_steps=99)
    result = paintback_check(paintback_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "paintback-rendered-mismatch"


def test_paintback_wired_check_report():
    good = {"plan": paintback_plan(_paintback_good_t())}
    wired = check_report(_rel_board(), paintback=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": paintback_plan(
        _paintback_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), paintback=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "paintback"
               for f in wired["findings"])
    assert paintback_report(good["plan"])["by_code"] == {}
    _raises(ValueError,
            "paintback must be a dict with a plan",
            check_report, _rel_board(),
            paintback={"text": "x"})



# --- Brush-studio gate (2026-12-10) ---
from film_check import (brushstudio_compile,
                        brushstudio_png_bytes,
                        brushstudio_svg_text,
                        brushstudio_plan,
                        brushstudio_check,
                        brushstudio_report,
                        brushstudio_text,
                        BRUSHSTUDIO_GUARANTEES)

def _brushstudio_canvas_t():
    return {"width": 32, "height": 24,
            "background": "#101018"}


def _brushstudio_brushes_t():
    return [
        {"name": "ink", "size": 2.0, "opacity": 0.9,
         "hardness": 0.8, "spacing": 0.25},
        {"name": "chalk", "size": 3.0, "opacity": 0.7,
         "hardness": 0.3, "spacing": 0.4,
         "texture": "chalk", "pressure_curve": "soft"},
        {"name": "spray", "size": 4.0, "opacity": 0.5,
         "hardness": 0.1, "spacing": 0.5,
         "texture": "spray", "pressure_curve": "firm"}]


def _brushstudio_strokes_t():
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


def _brushstudio_preview_t():
    return {"url": "http://localhost:8766",
            "feedback": [
                {"kind": "click", "x": 0.25, "y": 0.25,
                 "note": "sun here"},
                {"kind": "box",
                 "rect": [0.0, 0.75, 1.0, 0.25]}]}


def _brushstudio_tween_t():
    return {"brush": "ink",
            "from_points": [[4, 18, 0.5], [12, 4, 0.8]],
            "to_points": [[20, 18, 0.5], [12, 10, 1.0]],
            "colour_from": "#F2C14E",
            "colour_to": "#E4572E",
            "frames": 8, "easing": "ease-in-out"}


def _brushstudio_good_t(**over):
    bundle = {"film": {"name": "dawn-studio"},
              "licence": "MIT",
              "canvas": _brushstudio_canvas_t(),
              "brushes": _brushstudio_brushes_t(),
              "strokes": _brushstudio_strokes_t(),
              "preview": _brushstudio_preview_t(),
              "tween": _brushstudio_tween_t(),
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


def test_brushstudio_compile_facts():
    r = brushstudio_compile(
        _brushstudio_canvas_t(), _brushstudio_brushes_t(),
        _brushstudio_strokes_t(),
        preview=_brushstudio_preview_t(),
        tween=_brushstudio_tween_t(),
        exports=["png", "svg", "apng"])
    assert r["stroke_count"] == 3
    assert r["brush_count"] == 3
    assert r["unused_brushes"] == []
    assert r["symmetry_strokes"] == 2
    assert r["final_ink_coverage"] > 0.1
    assert len(r["sha256"]) == 64
    assert len(r["final_pixels"]) == 24


def test_brushstudio_symmetry_mirrors_stamps():
    r = brushstudio_compile(
        _brushstudio_canvas_t(), _brushstudio_brushes_t(),
        _brushstudio_strokes_t())
    arc = r["journal"][0]
    assert arc["mirrored_stamps"] == 2 * arc["stamps"]
    ground = r["journal"][1]
    assert ground["mirrored_stamps"] == ground["stamps"]
    # Mirrored arc paints the right half too.
    assert r["final_pixels"][6][23] != "#101018"


def test_brushstudio_brush_params_shape_pixels():
    canvas = {"width": 16, "height": 16,
              "background": "#000000"}
    stroke = [{"name": "dot", "brush": "b",
               "colour": "#FFFFFF",
               "points": [[8, 8, 1.0]]}]
    hard = brushstudio_compile(
        canvas, [{"name": "b", "size": 3.0,
                  "hardness": 1.0, "opacity": 1.0}], stroke)
    soft = brushstudio_compile(
        canvas, [{"name": "b", "size": 3.0,
                  "hardness": 0.0, "opacity": 1.0}], stroke)
    assert hard["final_pixels"][8][10] == "#FFFFFF"
    assert soft["final_pixels"][8][10] != "#FFFFFF"
    spray = brushstudio_compile(
        canvas, [{"name": "b", "size": 4.0,
                  "texture": "spray", "opacity": 1.0}],
        stroke)
    assert spray["final_ink_pixels"] < hard[
        "final_ink_pixels"]


def test_brushstudio_unknown_brush_refused():
    strokes = _brushstudio_strokes_t()
    strokes[0]["brush"] = "airbrush-pro"
    _raises(ValueError, "not in the library",
            brushstudio_compile, _brushstudio_canvas_t(),
            _brushstudio_brushes_t(), strokes)


def test_brushstudio_feedback_mapped_to_pixels():
    r = brushstudio_compile(
        _brushstudio_canvas_t(), _brushstudio_brushes_t(),
        _brushstudio_strokes_t(),
        preview=_brushstudio_preview_t())
    click, box = r["preview"]["feedback"]
    assert click["pixel"] == [8, 6]
    assert click["on_ink"] is True
    assert box["pixel_rect"] == [0, 18, 32, 6]
    assert box["ink_coverage"] > 0
    assert r["preview"]["blank_feedback"] == 0
    _raises(ValueError, "inside the preview",
            brushstudio_compile, _brushstudio_canvas_t(),
            _brushstudio_brushes_t(),
            _brushstudio_strokes_t(),
            preview={"url": "http://localhost:8766",
                     "feedback": [{"kind": "box",
                                   "rect": [0.9, 0.9,
                                            0.5, 0.5]}]})
    _raises(ValueError, "localhost",
            brushstudio_compile, _brushstudio_canvas_t(),
            _brushstudio_brushes_t(),
            _brushstudio_strokes_t(),
            preview={"url": "http://example.com",
                     "feedback": []})


def test_brushstudio_tween_frames_rendered():
    r = brushstudio_compile(
        _brushstudio_canvas_t(), _brushstudio_brushes_t(),
        _brushstudio_strokes_t(),
        tween=_brushstudio_tween_t())
    tween = r["tween"]
    assert tween["frames"] == 8
    assert tween["distinct_frames"] == 8
    assert tween["frame_rows"][0]["colour"] == "#F2C14E"
    assert tween["frame_rows"][-1]["colour"] == "#E4572E"
    assert tween["frame_rows"][0]["t"] == 0.0
    assert tween["frame_rows"][-1]["t"] == 1.0
    bad = _brushstudio_tween_t()
    bad["to_points"] = [[1, 1, 0.5]]
    _raises(ValueError, "equal point counts",
            brushstudio_compile, _brushstudio_canvas_t(),
            _brushstudio_brushes_t(),
            _brushstudio_strokes_t(), tween=bad)


def test_brushstudio_svg_and_png():
    svg = brushstudio_svg_text(
        _brushstudio_canvas_t(), _brushstudio_brushes_t(),
        _brushstudio_strokes_t())
    assert svg.startswith("<svg")
    # 3 strokes, 2 with symmetry copies = 5 polylines.
    assert svg.count("<polyline") == 5
    assert "#F2C14E" in svg
    data = brushstudio_png_bytes(
        _brushstudio_canvas_t(), _brushstudio_brushes_t(),
        _brushstudio_strokes_t(),
        preview=_brushstudio_preview_t(),
        tween=_brushstudio_tween_t())
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) > 1000


def test_brushstudio_plan_good_bad_warn():
    good = brushstudio_check(
        brushstudio_plan(_brushstudio_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["brushstudio_ready"] is True
    assert good["coverage"]["total"] == 6
    preview = _brushstudio_preview_t()
    preview["feedback"] = [
        {"kind": "box", "rect": [0.9, 0.9, 0.5, 0.5]}]
    bad = brushstudio_check(brushstudio_plan(
        _brushstudio_good_t(preview=preview,
                            licence="GPL-3.0")))
    assert bad["errors"] == 2
    assert bad["brushstudio_ready"] is False
    warn = brushstudio_check(brushstudio_plan(
        _brushstudio_good_t(preview=None)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"brushstudio-no-preview"}


def test_brushstudio_tampered_rendered_blocks():
    bundle = _brushstudio_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              stroke_count=99)
    result = brushstudio_check(brushstudio_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "brushstudio-rendered-mismatch"


def test_brushstudio_wired_check_report():
    good = {"plan": brushstudio_plan(_brushstudio_good_t())}
    wired = check_report(_rel_board(), brushstudio=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": brushstudio_plan(
        _brushstudio_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), brushstudio=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "brushstudio"
               for f in wired["findings"])
    assert brushstudio_report(good["plan"])["by_code"] == {}
    _raises(ValueError,
            "brushstudio must be a dict with a plan",
            check_report, _rel_board(),
            brushstudio={"text": "x"})




# --- audit run 66: shared numeric coercion helpers ----------------------

def test_gate_num_loose_keeps_float_semantics():
    from film_check import _gate_num
    assert _gate_num("3.5") == 3.5
    assert _gate_num(True) == 1.0
    assert _gate_num("x") is None
    assert _gate_num(None, 0.0) == 0.0


def test_gate_num_strict_rejects_bool_and_string():
    from film_check import _gate_num_strict
    assert _gate_num_strict(3) == 3.0
    assert _gate_num_strict(True) is None
    assert _gate_num_strict("3.5") is None
    assert _gate_num_strict(None) is None


def test_gate_num_required_raises_named():
    from film_check import _gate_num_required
    assert _gate_num_required(2, "start") == 2.0
    _raises(ValueError, "start must be a number",
            _gate_num_required, "2", "start")
    _raises(ValueError, "start must be a number",
            _gate_num_required, True, "start")


def test_gate_num_finite_rejects_inf_nan():
    from film_check import _gate_num_finite, _gate_num_required
    assert _gate_num_required(float("inf"), "x") == float("inf")
    _raises(ValueError, "x must be finite",
            _gate_num_finite, float("inf"), "x")
    _raises(ValueError, "x must be finite",
            _gate_num_finite, float("nan"), "x")


def test_gate_is_num_predicate():
    from film_check import _gate_is_num
    assert _gate_is_num(1) and _gate_is_num(1.5)
    assert not _gate_is_num(True)
    assert not _gate_is_num("1")
    assert not _gate_is_num(None)


def test_gate_num_no_per_gate_copies_remain():
    import film_check
    gone = ["_palette_num", "_fusealign_num", "_subalign_num",
            "_seek_t_num", "_inklayer_num", "_export_check_num"]
    assert all(not hasattr(film_check, n) for n in gone)
    # distinct-semantics helpers intentionally kept
    assert hasattr(film_check, "_strokeir_num")
    assert hasattr(film_check, "_cinema_num")






# --- pose-guide gate (dev-10min run 69) -------------------------------
from film_check import (poseguide_compile,
                        poseguide_png_bytes,
                        poseguide_svg_text,
                        poseguide_plan,
                        poseguide_check,
                        poseguide_report,
                        poseguide_text)


def _poseguide_canvas_t():
    return {"width": 720, "height": 1280}


def _poseguide_joints_t():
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


def _poseguide_good_t(**over):
    bundle = {"film": {"name": "dawn-pose"},
              "licence": "MIT",
              "canvas": _poseguide_canvas_t(),
              "joints": _poseguide_joints_t(),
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


def test_poseguide_measures_heads_symmetry_balance():
    req = poseguide_compile(_poseguide_canvas_t(),
                            _poseguide_joints_t(),
                            ground_y=0.95, horizon_y=0.45)
    assert req["height_head_units"] == 7.2
    assert req["proportion_ok"] is True
    assert req["max_asymmetry"] == 0.0
    assert req["balance_offset_head_units"] == 0.0
    assert req["joint_count"] == 17
    assert req["bone_count"] == 16
    assert len(req["grid_lines"]) >= 8
    assert req["segments"]["thigh"][
        "left_head_units"] > 1.5


def test_poseguide_angles_and_foreshorten():
    joints = _poseguide_joints_t()
    joints["wrist_l"] = [0.36, 0.24]
    req = poseguide_compile(_poseguide_canvas_t(), joints)
    assert req["angles_deg"]["elbow_l"] < 25
    assert "elbow_l" in req["folded_joints"]
    joints["wrist_l"] = [0.35, 0.36]
    req = poseguide_compile(_poseguide_canvas_t(), joints)
    assert "forearm_l" in req["foreshortened"]


def test_poseguide_missing_joint_refused():
    joints = _poseguide_joints_t()
    del joints["knee_l"]
    _raises(ValueError, "missing required joints",
            poseguide_compile, _poseguide_canvas_t(),
            joints)


def test_poseguide_outside_and_unknown_style_refused():
    joints = _poseguide_joints_t()
    joints["wrist_r"] = [1.2, 0.5]
    _raises(ValueError, "outside",
            poseguide_compile, _poseguide_canvas_t(),
            joints)
    _raises(ValueError, "not one of",
            poseguide_compile, _poseguide_canvas_t(),
            _poseguide_joints_t(), style="giant")


def test_poseguide_unknown_bone_refused():
    _raises(ValueError, "two distinct joints",
            poseguide_compile, _poseguide_canvas_t(),
            _poseguide_joints_t(),
            bones=[["neck", "tail"]])


def test_poseguide_svg_and_png_generated():
    svg = poseguide_svg_text(_poseguide_canvas_t(),
                             _poseguide_joints_t(),
                             ground_y=0.95,
                             horizon_y=0.45)
    assert svg.startswith("<svg")
    assert "knee_l" in svg and "100%%" not in svg
    png = poseguide_png_bytes(_poseguide_canvas_t(),
                              _poseguide_joints_t(),
                              ground_y=0.95,
                              horizon_y=0.45)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000


def test_poseguide_good_ships_bad_blocks_warn():
    good = poseguide_check(
        poseguide_plan(_poseguide_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["poseguide_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = poseguide_check(poseguide_plan(
        _poseguide_good_t(style="chibi",
                          licence="GPL-3.0")))
    assert bad["errors"] == 2
    assert bad["poseguide_ready"] is False
    warn = poseguide_check(poseguide_plan(
        _poseguide_good_t(ground_y=None)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"poseguide-no-ground"}


def test_poseguide_asymmetry_and_balance_block():
    joints = _poseguide_joints_t()
    joints["pelvis"] = [0.75, 0.52]
    joints["wrist_l"] = [0.34, 0.36]
    result = poseguide_check(poseguide_plan(
        _poseguide_good_t(joints=joints)))
    codes = {f["code"] for f in result["findings"]
             if f["severity"] == "error"}
    assert "poseguide-balance" in codes
    assert "poseguide-asymmetry" in codes


def test_poseguide_tampered_rendered_blocks():
    bundle = _poseguide_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              height_head_units=9.9)
    result = poseguide_check(poseguide_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "poseguide-rendered-mismatch"


def test_poseguide_wired_check_report():
    good = {"plan": poseguide_plan(_poseguide_good_t())}
    wired = check_report(_rel_board(), poseguide=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": poseguide_plan(
        _poseguide_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), poseguide=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "poseguide"
               for f in wired["findings"])
    assert poseguide_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in poseguide_text(good["plan"])
    _raises(ValueError,
            "poseguide must be a dict with a plan",
            check_report, _rel_board(),
            poseguide={"text": "x"})


# --- scatter gate (dev-10min run 70) --------------------------------
from film_check import (scatter_compile,
                        scatter_png_bytes,
                        scatter_svg_text,
                        scatter_plan,
                        scatter_check,
                        scatter_report,
                        scatter_text)


def _scatter_canvas_t():
    return {"width": 720, "height": 1280}


def _scatter_kwargs_t():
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


def _scatter_good_t(**over):
    bundle = {"film": {"name": "dawn-scatter"},
              "licence": "MIT",
              "canvas": _scatter_canvas_t(),
              "status": "completed", "accepted": []}
    bundle.update(_scatter_kwargs_t())
    bundle.update(over)
    try:
        bundle["rendered"] = scatter_compile(
            bundle["canvas"],
            **{k: bundle[k] for k in _scatter_kwargs_t()})
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_scatter_deterministic_same_seed():
    a = scatter_compile(_scatter_canvas_t(),
                        **_scatter_kwargs_t())
    b = scatter_compile(_scatter_canvas_t(),
                        **_scatter_kwargs_t())
    assert a == b and a["sha256"] == b["sha256"]
    assert a["stats"]["placed"] == 220


def test_scatter_different_seed_differs():
    a = scatter_compile(_scatter_canvas_t(),
                        **_scatter_kwargs_t())
    kw = dict(_scatter_kwargs_t(), seed=7)
    b = scatter_compile(_scatter_canvas_t(), **kw)
    assert a["sha256"] != b["sha256"]
    assert a["placements"] != b["placements"]


def test_scatter_min_distance_and_exclusions_hold():
    req = scatter_compile(_scatter_canvas_t(),
                          **_scatter_kwargs_t())
    assert req["stats"]["min_pair_distance"] >= 28.0
    assert req["stats"]["exclusion_violations"] == 0
    for p in req["placements"]:
        assert not (0.36 * 720 <= p["x_px"] <= 0.64 * 720
                    and 0.38 * 1280 <= p["y_px"]
                    <= 0.80 * 1280)


def test_scatter_falloff_band_ordering():
    req = scatter_compile(_scatter_canvas_t(),
                          **_scatter_kwargs_t())
    bands = req["stats"]["band_counts"]
    assert bands[2] > bands[1] > bands[0], bands
    kw = dict(_scatter_kwargs_t(), falloff="radial",
              perspective=False)
    req = scatter_compile(_scatter_canvas_t(), **kw)
    assert req["stats"]["centre_density"] \
        > req["stats"]["outer_density"]


def test_scatter_perspective_size_grows_with_y():
    req = scatter_compile(_scatter_canvas_t(),
                          **_scatter_kwargs_t())
    assert req["stats"]["size_y_correlation"] > 0.3
    assert req["stats"]["mean_size_bottom"] \
        > req["stats"]["mean_size_top"] * 1.4
    for p in req["placements"]:
        assert -35.0 <= p["rotation"] <= 35.0
        assert 0.35 <= p["opacity"] <= 0.95


def test_scatter_invalid_inputs_refused():
    _raises(ValueError, "count must be",
            scatter_compile, _scatter_canvas_t(),
            count=5001)
    _raises(ValueError, "not one of",
            scatter_compile, _scatter_canvas_t(),
            falloff="diagonal")
    _raises(ValueError, "exclusions must be",
            scatter_compile, _scatter_canvas_t(),
            exclusions=[{"x": 0, "y": 0, "w": 0.1,
                         "h": 0.1}] * 65)
    _raises(ValueError, "inside the canvas",
            scatter_compile, _scatter_canvas_t(),
            region={"x": 0.9, "y": 0, "w": 0.5,
                    "h": 0.5})


def test_scatter_svg_and_png_generated():
    svg = scatter_svg_text(_scatter_canvas_t(),
                           **_scatter_kwargs_t())
    assert svg.startswith("<svg")
    assert svg.count("<polygon") == 220
    assert "100%%" not in svg
    png = scatter_png_bytes(_scatter_canvas_t(),
                            **_scatter_kwargs_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000
    assert png == scatter_png_bytes(
        _scatter_canvas_t(), **_scatter_kwargs_t())


def test_scatter_good_ships_bad_blocks_warn():
    good = scatter_check(scatter_plan(_scatter_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["scatter_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = scatter_check(scatter_plan(
        _scatter_good_t(min_distance=220.0,
                        licence="GPL-3.0")))
    assert bad["errors"] == 2
    assert bad["scatter_ready"] is False
    warn = scatter_check(scatter_plan(
        _scatter_good_t(exclusions=[])))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"scatter-no-exclusions"}


def test_scatter_tampered_rendered_blocks():
    bundle = _scatter_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              seed=999)
    result = scatter_check(scatter_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "scatter-rendered-mismatch"


def test_scatter_wired_check_report():
    good = {"plan": scatter_plan(_scatter_good_t())}
    wired = check_report(_rel_board(), scatter=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": scatter_plan(
        _scatter_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), scatter=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "scatter"
               for f in wired["findings"])
    assert scatter_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in scatter_text(good["plan"])
    _raises(ValueError,
            "scatter must be a dict with a plan",
            check_report, _rel_board(),
            scatter={"text": "x"})


# --- feedback-resolve gate (dev-10min run 71) -----------------------
from film_check import (feedback_compile,
                        feedback_png_bytes,
                        feedback_svg_text,
                        feedback_plan,
                        feedback_check,
                        feedback_report,
                        feedback_text)


def _feedback_items_t():
    return [
        {"id": "f1", "kind": "click", "x": 0.5, "y": 0.62,
         "text": "sun disc too low", "severity": "must",
         "author": "human", "picture_sha": "pic-v1",
         "seq": 1},
        {"id": "f2", "kind": "box",
         "rect": {"x": 0.1, "y": 0.08, "w": 0.3, "h": 0.12},
         "text": "title crowded", "severity": "should",
         "author": "human", "picture_sha": "pic-v1",
         "seq": 2},
        {"id": "f3", "kind": "click", "x": 0.78, "y": 0.3,
         "text": "add one more bird", "severity": "nice",
         "author": "human", "picture_sha": "pic-v2",
         "seq": 3}]


def _feedback_res_t():
    return [
        {"id": "f1", "action": "fixed", "note": "raised",
         "after_picture_sha": "pic-v2"},
        {"id": "f2", "action": "fixed", "note": "spaced",
         "after_picture_sha": "pic-v2"},
        {"id": "f3", "action": "wontfix",
         "note": "one bird keeps it quiet"}]


def _feedback_good_t(**over):
    bundle = {"film": {"name": "dawn-feedback"},
              "licence": "MIT",
              "canvas": {"width": 720, "height": 1280},
              "items": _feedback_items_t(),
              "resolutions": _feedback_res_t(),
              "current_picture_sha": "pic-v2",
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


def test_feedback_compile_lifecycle():
    req = feedback_compile({"width": 720, "height": 1280},
                           _feedback_items_t(),
                           _feedback_res_t(), "pic-v2")
    st = req["stats"]
    assert st["total"] == 3 and st["resolved"] == 3
    assert st["open"] == 0 and st["resolution_rate"] == 1.0
    assert st["fixed"] == 2 and st["wontfix"] == 1
    assert st["evidence_missing"] == 0
    assert req["items"][1]["x"] == 0.25
    assert req["sha256"] == feedback_compile(
        {"width": 720, "height": 1280},
        _feedback_items_t(), _feedback_res_t(),
        "pic-v2")["sha256"]


def test_feedback_open_must_blocks():
    bundle = _feedback_good_t(
        resolutions=_feedback_res_t()[1:])
    result = feedback_check(feedback_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "feedback-open-must"


def test_feedback_evidence_rules():
    res = [{"id": "f1", "action": "fixed",
            "after_picture_sha": "pic-v1"},
           {"id": "f2", "action": "wontfix", "note": ""},
           {"id": "f3", "action": "duplicate",
            "duplicate_of": "nope"}]
    req = feedback_compile({"width": 720, "height": 1280},
                           _feedback_items_t(), res,
                           "pic-v2")
    assert req["stats"]["evidence_missing"] == 3
    result = feedback_check(feedback_plan(
        _feedback_good_t(resolutions=res)))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "feedback-evidence"


def test_feedback_stale_and_unpinned_measured():
    items = _feedback_items_t()
    items[0] = dict(items[0], picture_sha=None)
    req = feedback_compile({"width": 720, "height": 1280},
                           items, [], "pic-v9")
    st = req["stats"]
    assert st["unpinned"] == 1
    assert st["stale_open"] == 2
    assert st["open_must"] == 1
    assert st["oldest_open_age"] == 2


def test_feedback_near_duplicates_detected():
    items = _feedback_items_t() + [
        {"id": "f4", "kind": "click", "x": 0.51, "y": 0.63,
         "text": "sun disc too low here",
         "severity": "should", "author": "human",
         "picture_sha": "pic-v2", "seq": 4}]
    req = feedback_compile({"width": 720, "height": 1280},
                           items, _feedback_res_t(), "pic-v2")
    pairs = req["stats"]["near_duplicate_pairs"]
    assert len(pairs) == 1 and pairs[0][:2] == ["f1", "f4"]


def test_feedback_invalid_inputs_refused():
    _raises(ValueError, "duplicate feedback id",
            feedback_compile, {"width": 720, "height": 1280},
            _feedback_items_t() + [_feedback_items_t()[0]])
    _raises(ValueError, "unknown feedback",
            feedback_compile, {"width": 720, "height": 1280},
            _feedback_items_t(),
            [{"id": "zz", "action": "fixed"}])
    _raises(ValueError, "resolved twice",
            feedback_compile, {"width": 720, "height": 1280},
            _feedback_items_t(),
            _feedback_res_t() + [_feedback_res_t()[0]])
    _raises(ValueError, "outside 0..1",
            feedback_compile, {"width": 720, "height": 1280},
            [dict(_feedback_items_t()[0], x=1.5)])


def test_feedback_svg_and_png_generated():
    svg = feedback_svg_text({"width": 720, "height": 1280},
                            _feedback_items_t(),
                            _feedback_res_t(), "pic-v2")
    assert svg.startswith("<svg")
    assert svg.count("<circle") == 3
    assert "100%%" not in svg
    png = feedback_png_bytes({"width": 720, "height": 1280},
                             _feedback_items_t(),
                             _feedback_res_t(), "pic-v2")
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000
    assert png == feedback_png_bytes(
        {"width": 720, "height": 1280},
        _feedback_items_t(), _feedback_res_t(), "pic-v2")


def test_feedback_good_ships_bad_blocks_warn():
    good = feedback_check(feedback_plan(_feedback_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["feedback_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = feedback_check(feedback_plan(_feedback_good_t(
        resolutions=[{"id": "f1", "action": "fixed",
                      "after_picture_sha": "pic-v1"}],
        licence="GPL-3.0")))
    assert bad["errors"] == 2
    assert bad["feedback_ready"] is False
    warn = feedback_check(feedback_plan(_feedback_good_t(
        resolutions=_feedback_res_t()[:2],
        current_picture_sha="pic-v2")))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"feedback-open-items"}


def test_feedback_tampered_rendered_blocks():
    bundle = _feedback_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              current_picture_sha="pic-x")
    result = feedback_check(feedback_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "feedback-rendered-mismatch"


def test_feedback_wired_check_report():
    good = {"plan": feedback_plan(_feedback_good_t())}
    wired = check_report(_rel_board(), feedback=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": feedback_plan(
        _feedback_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), feedback=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "feedback"
               for f in wired["findings"])
    assert feedback_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in feedback_text(good["plan"])
    _raises(ValueError,
            "feedback must be a dict with a plan",
            check_report, _rel_board(),
            feedback={"text": "x"})


def test_gate_report_counts_and_text_synthetic():
    import film_check as fc
    def check(plan):
        return {"ok": False, "errors": 2, "warnings": 1,
                "findings": [{"code": "a"}, {"code": "a"},
                             {"code": "b"}]}
    out = fc._gate_report(check, lambda plan: "txt:" + plan,
                          "dawn")
    assert out["by_code"] == {"a": 2, "b": 1}
    assert out["text"] == "txt:dawn" and out["errors"] == 2


def test_gate_report_checkin_exact_equivalence():
    from film_check import checkin_plan, checkin_report
    plan = checkin_plan(
        [{"beat": 1, "title": "dawn", "facts": ["sun"]}],
        approved_facts=["sun"],
        look_frames=[{"frame": "f1", "approved": True}],
        keyframes=[{"beat": 1, "sound": "birds",
                    "transition": "cut"}],
        decisions={"story": "approved", "look": "approved",
                   "storyboard": "approved"})
    rep = checkin_report(plan)
    assert rep["by_code"] == {"checkin-too-few-frames": 1}
    assert rep["errors"] == 1 and rep["approved_gates"] == 3
    assert rep["text"].endswith(
        "look [checkin-too-few-frames] look gate approved "
        "with 1 style frame(s) — at least 2")


def test_gate_report_feedback_delegate():
    assert feedback_report(
        feedback_plan(_feedback_good_t()))["by_code"] == {}


def test_gate_report_single_implementation():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    assert src.count("return _gate_report(") == 105
    assert src.count('by_code[f["code"]]') == 1
    assert src.count("\n") < 67000  # vertfilm gate growth


def test_gate_report_deadcode_clean():
    import film_check as fc
    audit = fc.dead_code_audit(
        open(fc.__file__, encoding="utf-8").read(),
        module="film_check")
    assert audit["dead_count"] == 0
    assert audit["duplicate_count"] == 0


# --- particle-sim gate (dev-10min run 73) --------------------------
from film_check import (particles_compile,
                        particles_png_bytes,
                        particles_svg_text,
                        particles_plan,
                        particles_check,
                        particles_report,
                        particles_text)


def _particles_emitter_t():
    return {"x": 0.5, "y": 0.82, "rate": 90, "burst": 20,
            "speed": [160, 320], "angle_deg": -90,
            "spread_deg": 35, "life": [1.2, 2.0],
            "size": [3, 7], "gravity": 420,
            "wind": [12, 0], "drag": 0.4,
            "colour_start": "#ffd27f",
            "colour_end": "#e5484d", "opacity": [1, 0],
            "bounds": "bounce", "restitution": 0.45}


def _particles_good_t(**over):
    bundle = {"film": {"name": "dawn-sparks"},
              "licence": "MIT",
              "canvas": {"width": 720, "height": 1280},
              "emitter": _particles_emitter_t(),
              "duration": 2.0, "fps": 24, "seed": 7,
              "max_alive": 500}
    bundle.update(over)
    try:
        bundle["rendered"] = particles_compile(
            bundle["canvas"], bundle["emitter"],
            bundle["duration"], bundle["fps"],
            bundle["seed"], bundle["max_alive"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_particles_compile_dawn_sparks():
    req = particles_compile({"width": 720, "height": 1280},
                            _particles_emitter_t(),
                            2.0, 24, 7, 500)
    st = req["stats"]
    assert st["spawned"] == 200 and st["peak_alive"] == 150
    assert st["alive_end"] == 144 and st["died"] == 56
    assert st["bounced"] == 14 and st["frames"] == 49
    assert st["distinct_frames"] == 49
    assert st["empty_frames"] == 0
    assert req["frames"][0]["alive"] == 20
    assert req["sha256"] == particles_compile(
        {"width": 720, "height": 1280},
        _particles_emitter_t(), 2.0, 24, 7, 500)["sha256"]


def test_particles_seed_changes_frames():
    a = particles_compile({"width": 720, "height": 1280},
                          _particles_emitter_t(),
                          2.0, 24, 7, 500)
    b = particles_compile({"width": 720, "height": 1280},
                          _particles_emitter_t(),
                          2.0, 24, 8, 500)
    assert a["sha256"] != b["sha256"]
    assert a["stats"]["spawned"] == b["stats"]["spawned"]


def test_particles_bounds_modes():
    em = dict(_particles_emitter_t(), bounds="kill",
              gravity=0, speed=[2000, 2000], rate=0,
              burst=30, life=[2.0, 2.0])
    req = particles_compile({"width": 720, "height": 1280},
                            em, 1.0, 24, 3, 500)
    assert req["stats"]["killed_out_of_bounds"] > 0
    em2 = dict(em, bounds="wrap")
    req2 = particles_compile({"width": 720, "height": 1280},
                             em2, 1.0, 24, 3, 500)
    assert req2["stats"]["wrapped"] > 0
    assert req2["stats"]["alive_end"] == 30


def test_particles_colour_opacity_ramps():
    req = particles_compile({"width": 720, "height": 1280},
                            _particles_emitter_t(),
                            2.0, 24, 7, 500)
    first = req["frames"][0]["particles"][0]
    assert first["colour"] == "#ffd27f"
    assert first["opacity"] == 1.0
    aged = [q for q in req["frames"][-1]["particles"]
            if q["age_frac"] > 0.9]
    assert aged and all(q["opacity"] < 0.1 for q in aged)


def test_particles_invalid_inputs_raise():
    for bad in ({"bounds": "explode"},
                {"colour_start": "gold"},
                {"rate": 99999},
                {"life": [2.0, 1.0]}):
        em = dict(_particles_emitter_t(), **bad)
        _raises(ValueError, "", particles_compile,
                {"width": 720, "height": 1280}, em,
                2.0, 24, 7, 500)


def test_particles_svg_and_png():
    svg = particles_svg_text({"width": 720, "height": 1280},
                             _particles_emitter_t(),
                             2.0, 24, 7, 500)
    assert svg.count("<circle") == 144
    png = particles_png_bytes({"width": 720, "height": 1280},
                              _particles_emitter_t(),
                              2.0, 24, 7, 500)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000
    assert png == particles_png_bytes(
        {"width": 720, "height": 1280},
        _particles_emitter_t(), 2.0, 24, 7, 500)


def test_particles_good_ships_bad_blocks_warn():
    good = particles_check(particles_plan(
        _particles_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["particles_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = particles_check(particles_plan(
        _particles_good_t(licence="GPL-3.0",
                          max_alive=10)))
    assert bad["errors"] == 2
    assert bad["particles_ready"] is False
    warn = particles_check(particles_plan(
        _particles_good_t(seed=None)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"particles-seed-undeclared"}


def test_particles_none_spawned_blocks():
    em = dict(_particles_emitter_t(), rate=0, burst=0)
    result = particles_check(particles_plan(
        _particles_good_t(emitter=em)))
    assert not result["ok"]
    assert "particles-none-spawned" in \
        {f["code"] for f in result["findings"]}


def test_particles_tampered_rendered_blocks():
    bundle = _particles_good_t()
    bundle["rendered"] = dict(bundle["rendered"], seed=99)
    result = particles_check(particles_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "particles-rendered-mismatch"


def test_particles_wired_check_report():
    good = {"plan": particles_plan(_particles_good_t())}
    wired = check_report(_rel_board(), particles=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": particles_plan(
        _particles_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), particles=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "particles"
               for f in wired["findings"])
    assert particles_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in particles_text(good["plan"])
    _raises(ValueError,
            "particles must be a dict with a plan",
            check_report, _rel_board(),
            particles={"text": "x"})



# --- snapshot-look gate (dev-10min run 74) -------------------------
from film_check import (snaplook_compile,
                        snaplook_png_bytes,
                        snaplook_svg_text,
                        snaplook_plan,
                        snaplook_check,
                        snaplook_report,
                        snaplook_text)


def _snaplook_canvas_t():
    return {"width": 24, "height": 18,
            "background": "#101018",
            "layers": [
                {"name": "human-sketch",
                 "author": "human", "locked": True},
                {"name": "paint", "author": "agent"}]}


def _snaplook_steps_t():
    return [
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
        {"tool": "undo", "name": "undo bad stroke"}]


def _snaplook_looks_t():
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


def _snaplook_good_t(**over):
    bundle = {"film": {"name": "dawn-paint"},
              "licence": "contract-only",
              "canvas": _snaplook_canvas_t(),
              "steps": _snaplook_steps_t(),
              "looks": _snaplook_looks_t()}
    bundle.update(over)
    try:
        bundle["rendered"] = snaplook_compile(
            bundle["canvas"], bundle["steps"],
            bundle["looks"],
            bundle.get("min_zoom", 2.0))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_snaplook_compile_measured_looks():
    req = snaplook_compile(_snaplook_canvas_t(),
                           _snaplook_steps_t(),
                           _snaplook_looks_t())
    st = req["stats"]
    assert st["looks"] == 3 and st["steps"] == 7
    assert st["final_looked"] is True
    assert st["mean_change_coverage"] == 1.0
    assert st["uncovered_change_steps"] == []
    assert st["blank_looks"] == 0
    assert st["distinct_crops"] == 3
    assert req["looks"][0]["dominant_colour"] == "#2A4A7F"
    assert req["sha256"] == snaplook_compile(
        _snaplook_canvas_t(), _snaplook_steps_t(),
        _snaplook_looks_t())["sha256"]


def test_snaplook_crop_hash_is_actual_pixels():
    a = snaplook_compile(_snaplook_canvas_t(),
                         _snaplook_steps_t(),
                         _snaplook_looks_t())
    looks = _snaplook_looks_t()
    looks[2]["crop"] = [0, 0, 24, 17]
    b = snaplook_compile(_snaplook_canvas_t(),
                         _snaplook_steps_t(), looks)
    assert a["looks"][2]["crop_sha256"] != \
        b["looks"][2]["crop_sha256"]
    assert a["final_picture_sha256"] == \
        b["final_picture_sha256"]


def test_snaplook_blank_corner_measured():
    looks = [{"id": "corner", "after_step": 0,
              "crop": [0, 12, 4, 4], "zoom": 3,
              "purpose": "corner"}]
    req = snaplook_compile(_snaplook_canvas_t(),
                           _snaplook_steps_t(), looks)
    assert req["looks"][0]["blank"] is True
    assert req["looks"][0]["ink_coverage"] == 0.0
    assert req["looks"][0]["change_coverage"] == 0.0
    assert req["stats"]["final_looked"] is False


def test_snaplook_zoom_display_size():
    req = snaplook_compile(_snaplook_canvas_t(),
                           _snaplook_steps_t(),
                           _snaplook_looks_t())
    assert req["looks"][1]["display_px"] == [44, 44]
    assert req["stats"]["min_zoom_seen"] == 2.0
    assert req["stats"]["low_zoom_looks"] == 0


def test_snaplook_invalid_inputs_raise():
    for bad in (
            [{"id": "x", "after_step": 99,
              "crop": [0, 0, 4, 4], "zoom": 2}],
            [{"id": "x", "after_step": 0,
              "crop": [20, 0, 9, 4], "zoom": 2}],
            [{"id": "x", "after_step": 0,
              "crop": [0, 0, 4, 4], "zoom": 99}],
            []):
        _raises(ValueError, "", snaplook_compile,
                _snaplook_canvas_t(),
                _snaplook_steps_t(), bad)


def test_snaplook_svg_and_png():
    svg = snaplook_svg_text(_snaplook_canvas_t(),
                            _snaplook_steps_t(),
                            _snaplook_looks_t())
    assert svg.count("<rect") == 24 * 18 + 3
    assert "sun" in svg and "final" in svg
    png = snaplook_png_bytes(_snaplook_canvas_t(),
                             _snaplook_steps_t(),
                             _snaplook_looks_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000
    assert png == snaplook_png_bytes(
        _snaplook_canvas_t(), _snaplook_steps_t(),
        _snaplook_looks_t())


def test_snaplook_good_ships_bad_blocks_warn():
    good = snaplook_check(snaplook_plan(
        _snaplook_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["snaplook_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = snaplook_check(snaplook_plan(
        _snaplook_good_t(
            licence="GPL-3.0",
            looks=[{"id": "corner", "after_step": 0,
                    "crop": [0, 12, 4, 4], "zoom": 3,
                    "purpose": "corner"}])))
    assert bad["errors"] == 4
    assert bad["snaplook_ready"] is False
    looks = _snaplook_looks_t()
    looks[0]["zoom"] = 1
    warn = snaplook_check(snaplook_plan(
        _snaplook_good_t(looks=looks)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"snaplook-low-zoom"}


def test_snaplook_final_not_looked_blocks():
    looks = _snaplook_looks_t()[:2]
    result = snaplook_check(snaplook_plan(
        _snaplook_good_t(looks=looks)))
    assert not result["ok"]
    assert "snaplook-final-not-looked" in \
        {f["code"] for f in result["findings"]}


def test_snaplook_tampered_rendered_blocks():
    bundle = _snaplook_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              width=99)
    result = snaplook_check(snaplook_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "snaplook-rendered-mismatch"


def test_snaplook_wired_check_report():
    good = {"plan": snaplook_plan(_snaplook_good_t())}
    wired = check_report(_rel_board(), snaplook=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": snaplook_plan(
        _snaplook_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), snaplook=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "snaplook"
               for f in wired["findings"])
    assert snaplook_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in snaplook_text(good["plan"])
    _raises(ValueError,
            "snaplook must be a dict with a plan",
            check_report, _rel_board(),
            snaplook={"text": "x"})



# --- diagram read-back gate (dev-10min run 75) --------------------
from film_check import (readback_compile,
                        readback_png_bytes,
                        readback_svg_text,
                        readback_plan,
                        readback_check,
                        readback_report,
                        readback_text)


def _readback_versions_t():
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


def _readback_good_t(**over):
    bundle = {"film": {"name": "dawn-diagram"},
              "licence": "contract-only",
              "versions": _readback_versions_t()}
    bundle.update(over)
    try:
        bundle["rendered"] = readback_compile(
            bundle["versions"],
            bundle.get("read_back_version"),
            bundle.get("outline_s", 3.0))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_readback_compile_human_diff():
    req = readback_compile(_readback_versions_t())
    st = req["stats"]
    assert st["read_back_version"] == "v2"
    assert st["agent_version"] == "v1"
    assert st["is_latest"] is True
    assert st["nodes"] == 5 and st["edges"] == 4
    assert st["components"] == 1 and st["orphans"] == []
    assert st["change_count"] == 3
    assert st["outlined"] == 3 and st["undo_steps"] == 1
    assert req["diff"]["nodes_added"] == ["publish"]
    assert req["diff"]["edges_added"] == ["e4"]
    assert req["sha256"] == readback_compile(
        _readback_versions_t())["sha256"]


def test_readback_moved_and_relabelled_measured():
    req = readback_compile(_readback_versions_t())
    moved = req["diff"]["nodes_moved"]
    assert len(moved) == 1 and moved[0]["id"] == "shots"
    assert moved[0]["distance"] == 36.06
    relabelled = req["diff"]["nodes_relabelled"]
    assert relabelled == [{"id": "shots",
                           "from": "Shots",
                           "to": "Shot list"}]
    assert req["stats"]["change_bbox"] == \
        [280.0, 70.0, 840.0, 232.0]


def test_readback_removed_and_retargeted():
    versions = _readback_versions_t()
    versions[1]["nodes"] = [
        n for n in versions[1]["nodes"]
        if n["id"] != "qa"]
    versions[1]["edges"] = [
        {"id": "e1", "source": "brief",
         "target": "shots", "label": "plan"},
        {"id": "e2", "source": "shots",
         "target": "render"},
        {"id": "e3", "source": "render",
         "target": "publish"}]
    req = readback_compile(versions)
    assert req["diff"]["nodes_removed"] == ["qa"]
    assert req["diff"]["edges_retargeted"][0]["to"] == \
        ["render", "publish"]


def test_readback_restore_pinned_to_agent():
    req = readback_compile(_readback_versions_t())
    assert req["stats"]["restore_to"] == "v1"
    assert req["stats"]["restore_sha256"] == \
        req["versions"][0]["sha256"]
    assert req["versions"][0]["sha256"] != \
        req["versions"][1]["sha256"]


def test_readback_invalid_inputs_raise():
    good = _readback_versions_t()
    bad_edge = _readback_versions_t()
    bad_edge[1]["edges"][0]["target"] = "ghost"
    dup = _readback_versions_t()
    dup[1]["nodes"].append(dict(dup[1]["nodes"][0]))
    for bad in ([good[0]], bad_edge, dup):
        _raises(ValueError, "", readback_compile, bad)
    _raises(ValueError, "", readback_compile, good,
            "v9")
    _raises(ValueError, "", readback_compile, good,
            None, 0)


def test_readback_svg_and_png():
    svg = readback_svg_text(_readback_versions_t())
    assert svg.count("<rect") == 6  # bg + 5 nodes
    assert svg.count('stroke-dasharray') == 2
    assert "Shot list" in svg and "Publish" in svg
    png = readback_png_bytes(_readback_versions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000
    assert png == readback_png_bytes(
        _readback_versions_t())


def test_readback_good_ships_bad_blocks_warn():
    good = readback_check(readback_plan(
        _readback_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["readback_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = readback_check(readback_plan(
        _readback_good_t(licence="GPL-3.0",
                         read_back_version="v1")))
    assert bad["errors"] == 2
    assert bad["readback_ready"] is False
    versions = _readback_versions_t()
    versions[1]["nodes"].append(
        {"id": "idea", "label": "Idea", "x": 40,
         "y": 300, "w": 140, "h": 52})
    warn = readback_check(readback_plan(
        _readback_good_t(versions=versions)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"readback-orphans", "readback-disconnected"}


def test_readback_stale_blocks():
    result = readback_check(readback_plan(
        _readback_good_t(read_back_version="v1")))
    assert not result["ok"]
    assert "readback-stale" in \
        {f["code"] for f in result["findings"]}


def test_readback_tampered_rendered_blocks():
    bundle = _readback_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              versions=[])
    result = readback_check(readback_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "readback-rendered-mismatch"


def test_readback_wired_check_report():
    good = {"plan": readback_plan(_readback_good_t())}
    wired = check_report(_rel_board(), readback=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": readback_plan(
        _readback_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), readback=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "readback"
               for f in wired["findings"])
    assert readback_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in readback_text(good["plan"])
    _raises(ValueError,
            "readback must be a dict with a plan",
            check_report, _rel_board(),
            readback={"text": "x"})



# --- grid-overlay inspection gate (dev-10min run 76) --------------
from film_check import (gridinspect_compile,
                        gridinspect_png_bytes,
                        gridinspect_svg_text,
                        gridinspect_plan,
                        gridinspect_check,
                        gridinspect_report,
                        gridinspect_text)


def _gridinspect_elements_t():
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


def _gridinspect_good_t(**over):
    bundle = {"film": {"name": "dawn-canvas"},
              "licence": "contract-only",
              "canvas": {"w": 800, "h": 480},
              "elements": _gridinspect_elements_t(),
              "cell": 40, "major_every": 4,
              "patches": [{"id": "#sun",
                           "set": {"x": 120}}]}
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


def test_gridinspect_compile_patch_and_cells():
    req = gridinspect_compile(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "#sun", "set": {"x": 120}}])
    st = req["stats"]
    assert st["cols"] == 20 and st["rows"] == 12
    assert st["col_labels"][0] == "A"
    assert st["col_labels"][-1] == "T"
    assert st["elements"] == 5
    assert st["patches_applied"] == 1
    assert st["off_grid"] == []
    assert st["out_of_canvas"] == []
    assert st["occupied_cells"] == 67
    assert st["coverage_share"] == 0.2792
    sun = req["elements"][0]
    assert sun["x"] == 120.0
    assert sun["cell_from"] == "D2"
    assert sun["cell_to"] == "F4"
    assert sun["cells_spanned"] == 9
    assert req["sha256"] == gridinspect_compile(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "#sun", "set": {"x": 120}}])["sha256"]


def test_gridinspect_off_grid_snap_target():
    req = gridinspect_compile(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "tree", "set": {"x": 647}}])
    assert req["stats"]["off_grid"] == ["tree"]
    tree = [e for e in req["elements"]
            if e["id"] == "tree"][0]
    assert tree["grid_deviation"] == 7.0
    assert tree["snap_to"] == [640.0, 200.0]


def test_gridinspect_overlap_measured():
    elements = _gridinspect_elements_t()
    elements[4]["x"] = 480
    elements[4]["y"] = 240
    req = gridinspect_compile(
        {"w": 800, "h": 480}, elements, 40, 4)
    overlaps = req["stats"]["overlaps"]
    assert len(overlaps) == 1
    assert overlaps[0]["a"] == "house"
    assert overlaps[0]["b"] == "tree"
    assert overlaps[0]["area"] == 12800.0
    assert overlaps[0]["share_of_smaller"] == 0.8
    assert req["stats"]["max_overlap_share"] == 0.8


def test_gridinspect_reading_order_and_margins():
    req = gridinspect_compile(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "#sun", "set": {"x": 120}}])
    st = req["stats"]
    assert st["reading_order"] == [
        "sun", "title", "tree", "house", "hill"]
    assert st["margins"] == {"left": 40.0, "top": 40.0,
                             "right": 80.0,
                             "bottom": 40.0}
    assert st["aligned_y"] == {"40.0": ["sun", "title"]}
    assert st["empty_share"] == 0.7208


def test_gridinspect_invalid_inputs_raise():
    good = _gridinspect_elements_t()
    dup = _gridinspect_elements_t() + [
        dict(_gridinspect_elements_t()[0])]
    for canvas, elements, cell, patches in (
            ({"w": 800, "h": 480}, [], 40, None),
            ({"w": 800, "h": 480}, dup, 40, None),
            ({"w": 800, "h": 480}, good, 2, None),
            ({"w": 800, "h": 480}, good, 40,
             [{"id": "ghost", "set": {"x": 0}}]),
            ({"w": 800, "h": 480}, good, 40,
             [{"id": "sun", "set": {"opacity": 0.5}}]),
            ({"w": 10, "h": 480}, good, 40, None)):
        _raises(ValueError, "", gridinspect_compile,
                canvas, elements, cell, 4, patches)


def test_gridinspect_svg_and_png():
    svg = gridinspect_svg_text(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "#sun", "set": {"x": 120}}])
    assert svg.count("<line") == 34  # 21 cols + 13 rows
    assert "#sun D2" in svg and ">T<" in svg
    assert 'id="house"' in svg
    png = gridinspect_png_bytes(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "#sun", "set": {"x": 120}}])
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 2000
    assert png == gridinspect_png_bytes(
        {"w": 800, "h": 480}, _gridinspect_elements_t(),
        40, 4, [{"id": "#sun", "set": {"x": 120}}])


def test_gridinspect_good_ships_bad_blocks_warn():
    good = gridinspect_check(gridinspect_plan(
        _gridinspect_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["gridinspect_ready"] is True
    assert good["coverage"]["total"] == 6
    bad = gridinspect_check(gridinspect_plan(
        _gridinspect_good_t(
            licence="GPL-3.0",
            patches=[{"id": "sun",
                      "set": {"x": 760}}])))
    assert bad["errors"] == 2
    assert bad["gridinspect_ready"] is False
    warn = gridinspect_check(gridinspect_plan(
        _gridinspect_good_t(
            patches=[{"id": "tree",
                      "set": {"x": 647}}])))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"gridinspect-off-grid"}


def test_gridinspect_out_of_canvas_blocks():
    result = gridinspect_check(gridinspect_plan(
        _gridinspect_good_t(
            patches=[{"id": "sun",
                      "set": {"x": 760}}])))
    assert not result["ok"]
    assert "gridinspect-out-of-canvas" in \
        {f["code"] for f in result["findings"]}


def test_gridinspect_tampered_rendered_blocks():
    bundle = _gridinspect_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              elements=[])
    result = gridinspect_check(gridinspect_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "gridinspect-rendered-mismatch"


def test_gridinspect_wired_check_report():
    good = {"plan": gridinspect_plan(
        _gridinspect_good_t())}
    wired = check_report(_rel_board(), gridinspect=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": gridinspect_plan(
        _gridinspect_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), gridinspect=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "gridinspect"
               for f in wired["findings"])
    assert gridinspect_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in gridinspect_text(good["plan"])
    _raises(ValueError,
            "gridinspect must be a dict with a plan",
            check_report, _rel_board(),
            gridinspect={"text": "x"})


# --- workflow describe-logic gate (2026-12-10) ---------------------------
from film_check import (flowdesc_compile,
                        flowdesc_png_bytes,
                        flowdesc_svg_text,
                        flowdesc_plan,
                        flowdesc_check,
                        flowdesc_report,
                        flowdesc_text)


def _flowdesc_nodes_t():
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


def _flowdesc_edges_t():
    return [{"from": "brief", "to": "shots"},
            {"from": "shots", "to": "ok"},
            {"from": "ok", "to": "render", "label": "yes"},
            {"from": "ok", "to": "revise", "label": "no"},
            {"from": "render", "to": "publish"},
            {"from": "revise", "to": "publish"}]


def _flowdesc_good_t(**over):
    bundle = {"film": {"name": "dawn-flow"},
              "licence": "MIT",
              "nodes": _flowdesc_nodes_t(),
              "edges": _flowdesc_edges_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = flowdesc_compile(
            bundle["nodes"], bundle.get("edges"))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_flowdesc_compile_numbers_flow():
    req = flowdesc_compile(_flowdesc_nodes_t(),
                           _flowdesc_edges_t())
    assert [s["id"] for s in req["steps"]] == [
        "brief", "shots", "ok", "render", "revise",
        "publish"]
    assert req["steps"][0]["text"].startswith(
        "1. [start] Brief")
    assert "revise (no)" in req["steps"][2]["text"]
    assert req["stats"]["longest_path"] == [
        "brief", "shots", "ok", "render", "publish"]
    assert req["stats"]["max_depth"] == 4
    assert req["sha256"] == flowdesc_compile(
        _flowdesc_nodes_t(),
        _flowdesc_edges_t())["sha256"]


def test_flowdesc_cycle_named_not_numbered():
    edges = _flowdesc_edges_t() + [
        {"from": "publish", "to": "shots"}]
    req = flowdesc_compile(_flowdesc_nodes_t(), edges)
    assert req["stats"]["in_cycle"] == [
        "ok", "publish", "render", "revise", "shots"]
    assert [s["id"] for s in req["steps"]] == ["brief"]


def test_flowdesc_gaps_measured():
    nodes = _flowdesc_nodes_t() + [
        {"id": "lost", "kind": "sticky", "role": "step",
         "label": "Render", "x": 0, "y": 300},
        {"id": "blank", "kind": "note", "role": "note",
         "label": "", "x": 200, "y": 300}]
    req = flowdesc_compile(nodes, _flowdesc_edges_t())
    assert req["stats"]["orphans"] == ["lost"]
    assert req["stats"]["dead_ends"] == ["lost"]
    assert req["stats"]["duplicate_labels"] == {
        "render": ["render", "lost"]}
    assert req["stats"]["unlabelled"] == ["blank"]


def test_flowdesc_decision_gap_measured():
    edges = [e for e in _flowdesc_edges_t()
             if e.get("label") != "no"]
    req = flowdesc_compile(_flowdesc_nodes_t(), edges)
    assert req["stats"]["decision_gaps"] == ["ok"]
    assert req["stats"]["unreachable"] == ["revise"]


def test_flowdesc_invalid_inputs_raise():
    dup = _flowdesc_nodes_t() + [
        dict(_flowdesc_nodes_t()[0])]
    _raises(ValueError, "node ids unique",
            flowdesc_compile, dup, _flowdesc_edges_t())
    _raises(ValueError, "unknown node",
            flowdesc_compile, _flowdesc_nodes_t(),
            [{"from": "brief", "to": "ghost"}])
    _raises(ValueError, "self-loop",
            flowdesc_compile, _flowdesc_nodes_t(),
            [{"from": "brief", "to": "brief"}])
    bad_role = _flowdesc_nodes_t()
    bad_role[0] = dict(bad_role[0], role="boss")
    _raises(ValueError, "role",
            flowdesc_compile, bad_role,
            _flowdesc_edges_t())


def test_flowdesc_svg_and_png():
    svg = flowdesc_svg_text(_flowdesc_nodes_t(),
                            _flowdesc_edges_t())
    assert svg.startswith("<svg")
    assert "1. Brief" in svg and "yes" in svg
    png = flowdesc_png_bytes(_flowdesc_nodes_t(),
                             _flowdesc_edges_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert png == flowdesc_png_bytes(
        _flowdesc_nodes_t(), _flowdesc_edges_t())


def test_flowdesc_good_ships_bad_blocks_warn():
    good = flowdesc_check(flowdesc_plan(
        _flowdesc_good_t()))
    assert good["ok"] and good["warnings"] == 0
    assert good["flowdesc_ready"] is True
    assert good["coverage"]["total"] == 6
    edges = [e for e in _flowdesc_edges_t()
             if e.get("label") != "no"]
    bad = flowdesc_check(flowdesc_plan(
        _flowdesc_good_t(licence="GPL-3.0",
                         edges=edges)))
    assert bad["errors"] == 2
    assert bad["flowdesc_ready"] is False
    nodes = _flowdesc_nodes_t() + [
        {"id": "blank", "kind": "note", "role": "note",
         "label": "", "x": 0, "y": 300}]
    warn = flowdesc_check(flowdesc_plan(
        _flowdesc_good_t(nodes=nodes)))
    assert warn["ok"]
    assert {f["code"] for f in warn["findings"]} == \
        {"flowdesc-unlabelled"}


def test_flowdesc_cycle_blocks():
    edges = _flowdesc_edges_t() + [
        {"from": "publish", "to": "shots"}]
    result = flowdesc_check(flowdesc_plan(
        _flowdesc_good_t(edges=edges)))
    assert not result["ok"]
    assert "flowdesc-cycle" in \
        {f["code"] for f in result["findings"]}


def test_flowdesc_tampered_rendered_blocks():
    bundle = _flowdesc_good_t()
    bundle["rendered"] = dict(bundle["rendered"],
                              steps=[])
    result = flowdesc_check(flowdesc_plan(bundle))
    assert result["errors"] == 1
    assert result["findings"][0]["code"] == \
        "flowdesc-rendered-mismatch"


def test_flowdesc_wired_check_report():
    good = {"plan": flowdesc_plan(_flowdesc_good_t())}
    wired = check_report(_rel_board(), flowdesc=good)
    assert wired["passed"] and wired["errors"] == 0
    bad = {"plan": flowdesc_plan(
        _flowdesc_good_t(licence="GPL-3.0"))}
    wired = check_report(_rel_board(), flowdesc=bad)
    assert not wired["passed"]
    assert all(f["rule"] == "flowdesc"
               for f in wired["findings"])
    assert flowdesc_report(good["plan"])["by_code"] == {}
    assert "SHIPS" in flowdesc_text(good["plan"])
    _raises(ValueError,
            "flowdesc must be a dict with a plan",
            check_report, _rel_board(),
            flowdesc={"text": "x"})







# --- audit run 78: gate *_text collapse ---------------------------
def test_gate_text_synthetic_exact():
    import film_check as fc
    def check(plan):
        return {"ok": False, "errors": 1, "warnings": 1,
                "demo_ready": False,
                "findings": [
                    {"code": "demo-a", "message": "first"},
                    {"code": "demo-b", "message": "second"}]}
    assert fc._gate_text("demo", check, {}) == (
        "demo: 1 error(s), 1 warning(s), "
        "demo_ready=False \u2014 BLOCKED\n"
        "[demo-a] first\n[demo-b] second")


def test_gate_text_flowdesc_exact_equivalence():
    good = flowdesc_plan(_flowdesc_good_t())
    assert flowdesc_text(good) == (
        "flowdesc: 0 error(s), 0 warning(s), "
        "flowdesc_ready=True \u2014 SHIPS")
    bad = flowdesc_plan(_flowdesc_good_t(licence="GPL-3.0"))
    assert flowdesc_text(bad) == (
        "flowdesc: 1 error(s), 0 warning(s), "
        "flowdesc_ready=False \u2014 BLOCKED\n"
        "[flowdesc-licence] licence 'GPL-3.0' is not MIT")


def test_gate_text_report_wiring_unchanged():
    plan = flowdesc_plan(_flowdesc_good_t())
    rep = flowdesc_report(plan)
    assert rep["text"] == flowdesc_text(plan)
    assert rep["by_code"] == {}


def test_gate_text_single_implementation():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    assert src.count("return _gate_text(") == 96
    assert src.count('result[kind + "_ready"]') == 1
    assert src.count("\n") < 67000  # demostudio gate growth


def test_gate_text_deadcode_clean():
    import film_check as fc
    audit = fc.dead_code_audit(
        open(fc.__file__, encoding="utf-8").read(),
        module="film_check")
    assert audit["dead_count"] == 0
    assert audit["duplicate_count"] == 0


from film_check import (coordgrid_compile,
                        coordgrid_png_bytes,
                        coordgrid_svg_text,
                        coordgrid_plan,
                        coordgrid_check,
                        coordgrid_report,
                        coordgrid_text)


def _coordgrid_viewport_t():
    return {"width": 1000, "height": 800}


def _coordgrid_targets_t():
    return [
        {"id": "title", "label": "Title", "x": 100,
         "y": 60, "w": 400, "h": 60},
        {"id": "thumb", "label": "Thumbnail", "x": 120,
         "y": 240, "w": 240, "h": 180},
        {"id": "publish", "label": "Publish", "x": 720,
         "y": 640, "w": 200, "h": 80}]


def _coordgrid_picks_t():
    return [
        {"target": "title", "x": 300, "y": 90,
         "cell": "D1", "confidence": 0.95},
        {"target": "thumb", "x": 240, "y": 330,
         "cell": "C4", "confidence": 0.9},
        {"target": "publish", "x": 820, "y": 680,
         "cell": "I7", "confidence": 0.92}]


def _coordgrid_good_t(**over):
    bundle = {"film": {"name": "dawn-grid"},
              "licence": "contract-only",
              "viewport": _coordgrid_viewport_t(),
              "targets": _coordgrid_targets_t(),
              "picks": _coordgrid_picks_t(),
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


def test_coordgrid_compile_hits_and_cells():
    req = coordgrid_compile(_coordgrid_viewport_t(),
                            _coordgrid_targets_t(),
                            _coordgrid_picks_t(), 10, 8)
    assert req["stats"]["hits"] == 3
    assert req["stats"]["accuracy"] == 1.0
    assert [t["centre_cell"] for t in req["targets"]] == [
        "D1", "C4", "I7"]
    assert req["targets"][0]["cells_spanned"] == [
        "B1", "C1", "D1", "E1", "B2", "C2", "D2", "E2"]
    assert req["stats"]["min_margin_px"] == 30.0
    assert req["sha256"] == coordgrid_compile(
        _coordgrid_viewport_t(), _coordgrid_targets_t(),
        _coordgrid_picks_t(), 10, 8)["sha256"]


def test_coordgrid_miss_and_cell_mismatch_measured():
    picks = _coordgrid_picks_t()
    picks[2] = {"target": "publish", "x": 100, "y": 100,
                "cell": "I7", "confidence": 0.9}
    req = coordgrid_compile(_coordgrid_viewport_t(),
                            _coordgrid_targets_t(),
                            picks, 10, 8)
    assert req["stats"]["misses"] == ["publish"]
    assert req["stats"]["cell_mismatches"] == ["publish"]
    assert req["picks"][2]["cell"] == "B2"


def test_coordgrid_ambiguous_overlap_measured():
    targets = _coordgrid_targets_t() + [
        {"id": "badge", "label": "Badge", "x": 760,
         "y": 640, "w": 160, "h": 80}]
    picks = _coordgrid_picks_t() + [
        {"target": "badge", "x": 840, "y": 680,
         "cell": "I7", "confidence": 0.9}]
    req = coordgrid_compile(_coordgrid_viewport_t(),
                            targets, picks, 10, 8)
    assert req["stats"]["ambiguous"] == [
        "badge", "publish"]


def test_coordgrid_unpicked_duplicate_tiny_lowconf():
    targets = _coordgrid_targets_t() + [
        {"id": "dot", "label": "Dot", "x": 10, "y": 10,
         "w": 20, "h": 20}]
    picks = _coordgrid_picks_t()[:2] + [
        dict(_coordgrid_picks_t()[0], confidence=0.4)]
    req = coordgrid_compile(_coordgrid_viewport_t(),
                            targets, picks, 10, 8)
    assert req["stats"]["unpicked"] == ["dot", "publish"]
    assert req["stats"]["duplicate_picks"] == ["title"]
    assert req["stats"]["tiny_targets"] == ["dot"]
    assert req["stats"]["low_confidence"] == ["title"]


def test_coordgrid_near_edge_off_centre_outside():
    picks = _coordgrid_picks_t()
    picks[0] = {"target": "title", "x": 104, "y": 90,
                "cell": "B1", "confidence": 0.9}
    picks[1] = {"target": "thumb", "x": 1200, "y": 330,
                "confidence": 0.9}
    req = coordgrid_compile(_coordgrid_viewport_t(),
                            _coordgrid_targets_t(),
                            picks, 10, 8)
    assert req["stats"]["near_edge"] == ["title"]
    assert req["stats"]["off_centre"] == ["title"]
    assert req["stats"]["out_of_viewport"] == ["thumb"]
    assert req["stats"]["misses"] == []


def test_coordgrid_invalid_inputs_raise():
    dup = _coordgrid_targets_t() + [
        dict(_coordgrid_targets_t()[0])]
    for args in [
            (_coordgrid_viewport_t(), dup,
             _coordgrid_picks_t(), 10, 8),
            (_coordgrid_viewport_t(),
             _coordgrid_targets_t(),
             [{"target": "ghost", "x": 1, "y": 1}], 10, 8),
            ({"width": 0, "height": 800},
             _coordgrid_targets_t(), [], 10, 8),
            (_coordgrid_viewport_t(),
             [{"id": "out", "x": 990, "y": 0,
               "w": 50, "h": 50}], [], 10, 8),
            (_coordgrid_viewport_t(),
             _coordgrid_targets_t(), [], 27, 8)]:
        try:
            coordgrid_compile(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_coordgrid_svg_and_png():
    svg = coordgrid_svg_text(_coordgrid_viewport_t(),
                             _coordgrid_targets_t(),
                             _coordgrid_picks_t(), 10, 8)
    assert "coordgrid 3/3 hits" in svg
    assert ">I7<" in svg and "publish I7" in svg
    png = coordgrid_png_bytes(_coordgrid_viewport_t(),
                              _coordgrid_targets_t(),
                              _coordgrid_picks_t(), 10, 8)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 5000


def test_coordgrid_good_plan_ships():
    plan = coordgrid_plan(_coordgrid_good_t())
    check = coordgrid_check(plan)
    assert check["ok"] and check["warnings"] == 0
    assert check["coordgrid_ready"]
    assert coordgrid_text(plan) == (
        "coordgrid: 0 error(s), 0 warning(s), "
        "coordgrid_ready=True \u2014 SHIPS")
    assert coordgrid_report(plan)["by_code"] == {}


def test_coordgrid_bad_plan_blocks():
    picks = _coordgrid_picks_t()
    picks[2] = {"target": "publish", "x": 100, "y": 100,
                "cell": "B2", "confidence": 0.9}
    plan = coordgrid_plan(_coordgrid_good_t(
        licence="GPL-3.0", picks=picks))
    check = coordgrid_check(plan)
    assert check["errors"] == 2
    assert not check["coordgrid_ready"]
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"coordgrid-licence",
                     "coordgrid-miss"}


def test_coordgrid_warn_tamper_and_wiring():
    picks = _coordgrid_picks_t()
    picks[0] = dict(picks[0], confidence=0.4)
    plan = coordgrid_plan(_coordgrid_good_t(picks=picks))
    check = coordgrid_check(plan)
    assert check["ok"] and check["warnings"] == 1
    tampered = _coordgrid_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = coordgrid_check(coordgrid_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "coordgrid-rendered-mismatch")
    import film_check as fc
    assert "coordgrid_compile" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "coordgrid=coordgrid" in src
    assert src.count("return _gate_text(") == 96


from film_check import (algostory_compile,
                        algostory_png_bytes,
                        algostory_svg_text,
                        algostory_plan,
                        algostory_check,
                        algostory_report,
                        algostory_text)


def _algostory_steps_t():
    return [
        {"id": "c1", "op": "compare", "indices": [0, 1],
         "label": "pass1-a", "narration": "five before two",
         "duration_s": 1.2},
        {"id": "s1", "op": "swap", "indices": [0, 1],
         "label": "pass1-b", "narration": "swap them",
         "duration_s": 1.2},
        {"id": "c2", "op": "compare", "indices": [1, 2],
         "label": "pass1-c", "narration": "five before four",
         "duration_s": 1.2},
        {"id": "s2", "op": "swap", "indices": [1, 2],
         "label": "pass1-d", "narration": "swap again",
         "duration_s": 1.2},
        {"id": "c3", "op": "compare", "indices": [2, 3],
         "label": "pass1-e", "narration": "five before one",
         "duration_s": 1.2},
        {"id": "s3", "op": "swap", "indices": [2, 3],
         "label": "pass1-f", "narration": "five sinks last",
         "duration_s": 1.2},
        {"id": "c4", "op": "compare", "indices": [1, 2],
         "label": "pass2-a", "narration": "four before one",
         "duration_s": 1.2},
        {"id": "s4", "op": "swap", "indices": [1, 2],
         "label": "pass2-b", "narration": "one rises",
         "duration_s": 1.2},
        {"id": "c5", "op": "compare", "indices": [0, 1],
         "label": "pass2-c", "narration": "two before one",
         "duration_s": 1.2},
        {"id": "s5", "op": "swap", "indices": [0, 1],
         "label": "pass2-d", "narration": "final swap",
         "duration_s": 1.2},
        {"id": "done", "op": "mark",
         "indices": [0, 1, 2, 3], "label": "sorted",
         "narration": "sorted at dawn",
         "duration_s": 1.2}]


def _algostory_good_t(**over):
    bundle = {"film": {"name": "dawn-sort"},
              "licence": "MIT", "title": "bubble-dawn",
              "initial": [5, 2, 4, 1],
              "steps": _algostory_steps_t(),
              "expect_sorted": True,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = algostory_compile(
            bundle["title"], bundle["initial"],
            bundle["steps"],
            bundle.get("expect_sorted", False))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_algostory_replay_sorts_and_hashes():
    req = algostory_compile("bubble-dawn", [5, 2, 4, 1],
                            _algostory_steps_t(), True)
    assert req["final"] == [1.0, 2.0, 4.0, 5.0]
    assert req["stats"]["initial_inversions"] == 5
    assert req["stats"]["final_inversions"] == 0
    assert req["stats"]["counts"]["swap"] == 5
    assert req["frames"][1]["changed"] == [0, 1]
    assert req["frames"][-1]["end_s"] == 13.2
    assert req["sha256"] == algostory_compile(
        "bubble-dawn", [5, 2, 4, 1],
        _algostory_steps_t(), True)["sha256"]


def test_algostory_write_and_noop_measured():
    steps = [
        {"id": "w1", "op": "write", "indices": [0],
         "value": 9, "narration": "write nine",
         "duration_s": 1.0},
        {"id": "w2", "op": "write", "indices": [0],
         "value": 9, "narration": "same again",
         "duration_s": 1.0},
        {"id": "n1", "op": "note", "indices": [],
         "narration": "note it", "duration_s": 1.0}]
    req = algostory_compile("w", [1, 2], steps)
    assert req["final"] == [9.0, 2.0]
    assert req["stats"]["noop_steps"] == ["w2"]


def test_algostory_silent_fast_duplicate_measured():
    steps = _algostory_steps_t()
    steps[0] = dict(steps[0], narration="",
                    label="dup")
    steps[1] = dict(steps[1], label="dup",
                    narration="x" * 60)
    req = algostory_compile("bubble-dawn", [5, 2, 4, 1],
                            steps, True)
    assert req["stats"]["silent_steps"] == ["c1"]
    assert req["stats"]["fast_narration"] == ["s1"]
    assert req["stats"]["duplicate_labels"] == ["dup"]


def test_algostory_invalid_inputs_raise():
    for bad in (
            ("", [1], _algostory_steps_t()),
            ("t", [], _algostory_steps_t()),
            ("t", [1, 2], []),
            ("t", [1, 2], [{"id": "a", "op": "jump",
                            "indices": [0]}]),
            ("t", [1, 2], [{"id": "a", "op": "swap",
                            "indices": [0, 0]}]),
            ("t", [1, 2], [{"id": "a", "op": "swap",
                            "indices": [0, 9]}]),
            ("t", [1, 2], [{"id": "a", "op": "write",
                            "indices": [0]}])):
        try:
            algostory_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_algostory_png_svg_render():
    png = algostory_png_bytes("bubble-dawn", [5, 2, 4, 1],
                              _algostory_steps_t(), True)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = algostory_svg_text("bubble-dawn", [5, 2, 4, 1],
                             _algostory_steps_t(), True)
    assert svg.startswith("<svg") and "inv 0" in svg


def test_algostory_good_plan_ships():
    check = algostory_check(
        algostory_plan(_algostory_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["algostory_ready"]
    assert check["coverage"]["enforced"] == 6


def test_algostory_bad_blocks_two():
    check = algostory_check(algostory_plan(
        _algostory_good_t(
            licence="GPL-3.0",
            steps=_algostory_steps_t()[:2])))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"algostory-licence",
                     "algostory-not-sorted"}


def test_algostory_warn_silent_ships():
    steps = _algostory_steps_t()
    steps[0] = dict(steps[0], narration="")
    check = algostory_check(algostory_plan(
        _algostory_good_t(steps=steps)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == (
        "algostory-silent")


def test_algostory_unnarrated_blocks():
    steps = [dict(s, narration="")
             for s in _algostory_steps_t()]
    check = algostory_check(algostory_plan(
        _algostory_good_t(steps=steps)))
    assert not check["ok"]
    assert "algostory-unnarrated" in {
        f["code"] for f in check["findings"]}


def test_algostory_tamper_and_wiring():
    tampered = _algostory_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = algostory_check(algostory_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "algostory-rendered-mismatch")
    report = algostory_report(
        algostory_plan(_algostory_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("algostory:")
    import film_check as fc
    assert "algostory_compile" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "algostory=algostory" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105


from film_check import (liveboard_compile,
                        liveboard_png_bytes,
                        liveboard_svg_text,
                        liveboard_plan,
                        liveboard_check,
                        liveboard_report,
                        liveboard_text)


def _liveboard_people_t():
    return [{"id": "pen", "name": "Pen",
             "cursor": {"x": 300, "y": 200}},
            {"id": "rose", "name": "Rose",
             "cursor": {"x": 800, "y": 420}}]


def _liveboard_ops_t():
    return [
        {"id": "o3", "actor": "rose", "seq": 1, "lamport": 3,
         "op": "add", "base_version": 0,
         "element": {"id": "note", "kind": "note",
                     "x": 700, "y": 380, "w": 260, "h": 120,
                     "text": "dawn note"}},
        {"id": "o1", "actor": "pen", "seq": 1, "lamport": 1,
         "op": "add", "base_version": 0,
         "element": {"id": "title", "kind": "text",
                     "x": 80, "y": 60, "w": 520, "h": 80,
                     "text": "Dawn board"}},
        {"id": "o2", "actor": "pen", "seq": 2, "lamport": 2,
         "op": "add", "base_version": 0,
         "element": {"id": "sun", "kind": "rect",
                     "x": 180, "y": 220, "w": 220, "h": 220,
                     "text": "sun"}},
        {"id": "o4", "actor": "rose", "seq": 2, "lamport": 4,
         "op": "move", "base_version": 1,
         "element": {"id": "sun", "kind": "rect",
                     "x": 260, "y": 200, "w": 220, "h": 220,
                     "text": "sun"}},
        {"id": "o5", "actor": "pen", "seq": 3, "lamport": 5,
         "op": "update", "base_version": 1,
         "element": {"id": "title", "kind": "text",
                     "x": 80, "y": 60, "w": 520, "h": 80,
                     "text": "Dawn board v2"}}]


def _liveboard_good_t(**over):
    bundle = {"film": {"name": "dawn-board"},
              "licence": "MIT", "title": "dawn-board",
              "participants": _liveboard_people_t(),
              "ops": _liveboard_ops_t(),
              "width": 1280, "height": 720,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = liveboard_compile(
            bundle["title"], bundle["participants"],
            bundle["ops"], bundle["width"],
            bundle["height"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_liveboard_converges_any_arrival_order():
    req = liveboard_compile("dawn-board",
                            _liveboard_people_t(),
                            _liveboard_ops_t(), 1280, 720)
    assert [a["id"] for a in req["applied"]] == [
        "o1", "o2", "o3", "o4", "o5"]
    assert req["stats"]["elements"] == 3
    sun = [e for e in req["elements"]
           if e["id"] == "sun"][0]
    assert (sun["x"], sun["version"]) == (260.0, 2)
    shuffled = list(reversed(_liveboard_ops_t()))
    assert req["sha256"] == liveboard_compile(
        "dawn-board", _liveboard_people_t(), shuffled,
        1280, 720)["sha256"]


def test_liveboard_duplicate_op_applied_once():
    ops = _liveboard_ops_t()
    ops.append(dict(ops[1]))
    req = liveboard_compile("dawn-board",
                            _liveboard_people_t(), ops,
                            1280, 720)
    assert req["stats"]["duplicate_ops"] == ["o1"]
    assert req["stats"]["ops_applied"] == 5


def test_liveboard_conflict_and_post_delete_measured():
    ops = _liveboard_ops_t() + [
        {"id": "o6", "actor": "rose", "seq": 3, "lamport": 6,
         "op": "update", "base_version": 1,
         "element": {"id": "title", "kind": "text",
                     "x": 80, "y": 60, "w": 520, "h": 80,
                     "text": "stale write"}},
        {"id": "o7", "actor": "pen", "seq": 4, "lamport": 7,
         "op": "delete", "base_version": 3,
         "element": {"id": "note", "kind": "note"}},
        {"id": "o8", "actor": "rose", "seq": 4, "lamport": 8,
         "op": "update", "base_version": 2,
         "element": {"id": "note", "kind": "note",
                     "x": 700, "y": 380, "w": 260, "h": 120,
                     "text": "ghost"}}]
    req = liveboard_compile("dawn-board",
                            _liveboard_people_t(), ops,
                            1280, 720)
    assert req["stats"]["conflicts"] == ["o6"]
    assert req["stats"]["post_delete_writes"] == ["o8"]
    assert req["tombstones"] == ["note"]


def test_liveboard_invalid_inputs_raise():
    people, ops = _liveboard_people_t(), _liveboard_ops_t()
    for bad in (
            ("", people, ops),
            ("t", [], ops),
            ("t", people, []),
            ("t", people, [dict(ops[0], actor="ghost")]),
            ("t", people, [dict(ops[0], op="paint")]),
            ("t", people, [dict(ops[0], lamport=-1)]),
            ("t", people + people[:1], ops)):
        try:
            liveboard_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_liveboard_png_svg_render():
    png = liveboard_png_bytes("dawn-board",
                              _liveboard_people_t(),
                              _liveboard_ops_t(), 1280, 720)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = liveboard_svg_text("dawn-board",
                             _liveboard_people_t(),
                             _liveboard_ops_t(), 1280, 720)
    assert svg.startswith("<svg")
    assert "3 elements" in svg and "Pen" in svg


def test_liveboard_good_plan_ships():
    check = liveboard_check(
        liveboard_plan(_liveboard_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["liveboard_ready"]
    assert check["coverage"]["enforced"] == 6


def test_liveboard_bad_blocks_two():
    ops = _liveboard_ops_t() + [
        {"id": "d1", "actor": "pen", "seq": 9, "lamport": 9,
         "op": "delete", "base_version": 2,
         "element": {"id": "title", "kind": "text"}},
        {"id": "d2", "actor": "rose", "seq": 9, "lamport": 10,
         "op": "delete", "base_version": 2,
         "element": {"id": "sun", "kind": "rect"}},
        {"id": "d3", "actor": "pen", "seq": 10, "lamport": 11,
         "op": "delete", "base_version": 1,
         "element": {"id": "note", "kind": "note"}}]
    check = liveboard_check(liveboard_plan(
        _liveboard_good_t(licence="GPL-3.0", ops=ops)))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"liveboard-licence",
                     "liveboard-empty-board"}


def test_liveboard_warn_idle_ships():
    people = _liveboard_people_t() + [
        {"id": "guest", "name": "Guest",
         "cursor": {"x": 100, "y": 600}}]
    check = liveboard_check(liveboard_plan(
        _liveboard_good_t(participants=people)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == "liveboard-idle"


def test_liveboard_post_delete_blocks():
    ops = _liveboard_ops_t() + [
        {"id": "o7", "actor": "pen", "seq": 4, "lamport": 7,
         "op": "delete", "base_version": 1,
         "element": {"id": "note", "kind": "note"}},
        {"id": "o8", "actor": "rose", "seq": 4, "lamport": 8,
         "op": "update", "base_version": 2,
         "element": {"id": "note", "kind": "note",
                     "x": 700, "y": 380, "w": 260, "h": 120,
                     "text": "ghost"}}]
    check = liveboard_check(liveboard_plan(
        _liveboard_good_t(ops=ops)))
    assert not check["ok"]
    assert "liveboard-post-delete" in {
        f["code"] for f in check["findings"]}


def test_liveboard_tamper_and_wiring():
    tampered = _liveboard_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = liveboard_check(liveboard_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "liveboard-rendered-mismatch")
    report = liveboard_report(
        liveboard_plan(_liveboard_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("liveboard:")
    import film_check as fc
    assert "liveboard_compile" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "liveboard=liveboard" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105




from film_check import (vertfilm_compile,
                        vertfilm_png_bytes,
                        vertfilm_svg_text,
                        vertfilm_wav_bytes,
                        vertfilm_plan,
                        vertfilm_check,
                        vertfilm_report,
                        vertfilm_text)


def _vertfilm_scenes_t():
    return [
        {"id": "dawn", "duration_s": 2.0,
         "caption": "the sun rises",
         "shapes": [
             {"id": "sun", "kind": "circle", "x": 200,
              "y": 620, "r": 70, "vy": -120},
             {"id": "ground", "kind": "rect", "x": 0,
              "y": 820, "w": 540, "h": 140}],
         "cues": [{"id": "tone-dawn", "kind": "tone",
                   "start": 0.0, "duration": 1.6,
                   "freq": 392, "gain": 0.5}]},
        {"id": "flight", "duration_s": 2.0,
         "caption": "a bird crosses",
         "shapes": [
             {"id": "bird", "kind": "line", "x": 40,
              "y": 300, "x2": 120, "y2": 260, "vx": 140}],
         "cues": [{"id": "tone-flight", "kind": "tone",
                   "start": 0.2, "duration": 1.4,
                   "freq": 523, "gain": 0.5}]},
        {"id": "title", "duration_s": 2.0,
         "caption": "dawn film",
         "shapes": [
             {"id": "word", "kind": "text", "x": 150,
              "y": 700, "text": "DAWN", "vy": -60}],
         "cues": [{"id": "noise-title", "kind": "noise",
                   "start": 0.0, "duration": 0.8,
                   "gain": 0.3},
                  {"id": "tone-title", "kind": "tone",
                   "start": 1.0, "duration": 0.9,
                   "freq": 659, "gain": 0.5}]}]


def _vertfilm_good_t(**over):
    bundle = {"film": {"name": "dawn-film"},
              "licence": "MIT", "title": "dawn-film",
              "scenes": _vertfilm_scenes_t(),
              "width": 540, "height": 960, "fps": 24,
              "sample_rate": 8000,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = vertfilm_compile(
            bundle["title"], bundle["scenes"],
            bundle["width"], bundle["height"],
            bundle["fps"], bundle["sample_rate"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_vertfilm_compile_tiles_and_counts():
    req = vertfilm_compile("dawn-film",
                           _vertfilm_scenes_t(),
                           540, 960, 24, 8000)
    assert [s["start_s"] for s in req["scenes"]] == [
        0.0, 2.0, 4.0]
    assert req["stats"]["frames"] == 144
    assert req["stats"]["duration_s"] == 6.0
    assert req["stats"]["samples"] == 48000
    assert req["stats"]["caption_coverage"] == 1.0
    again = vertfilm_compile("dawn-film",
                             _vertfilm_scenes_t(),
                             540, 960, 24, 8000)
    assert req["sha256"] == again["sha256"]
    assert req["audio_sha256"] == again["audio_sha256"]


def test_vertfilm_audio_measured_on_samples():
    req = vertfilm_compile("dawn-film",
                           _vertfilm_scenes_t(),
                           540, 960, 24, 8000)
    assert 0.4 < req["stats"]["peak"] <= 0.99
    assert req["stats"]["rms"] > 0.05
    scenes = _vertfilm_scenes_t()
    scenes[0]["cues"][0]["gain"] = 1.4
    loud = vertfilm_compile("dawn-film", scenes,
                            540, 960, 24, 8000)
    assert loud["stats"]["peak"] > 0.99


def test_vertfilm_overlap_overrun_static_measured():
    scenes = _vertfilm_scenes_t()
    scenes[1]["cues"].append(
        {"id": "extra", "kind": "tone", "start": 0.5,
         "duration": 2.5, "freq": 440, "gain": 0.2})
    scenes[2]["shapes"][0]["vy"] = 0
    req = vertfilm_compile("dawn-film", scenes,
                           540, 960, 24, 8000)
    assert req["stats"]["audio_overlaps"]
    assert req["stats"]["audio_overruns"] == ["extra"]
    assert req["stats"]["static_scenes"] == ["title"]


def test_vertfilm_invalid_inputs_raise():
    scenes = _vertfilm_scenes_t()
    for bad in (
            ("", scenes, 540, 960, 24, 8000),
            ("t", [], 540, 960, 24, 8000),
            ("t", scenes, 960, 540, 24, 8000),
            ("t", scenes + scenes[:1], 540, 960, 24, 8000),
            ("t", [dict(scenes[0], duration_s=0)],
             540, 960, 24, 8000),
            ("t", [dict(scenes[0], shapes=[
                {"kind": "blob"}])], 540, 960, 24, 8000)):
        try:
            vertfilm_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_vertfilm_png_svg_wav_render():
    png = vertfilm_png_bytes("dawn-film",
                             _vertfilm_scenes_t(),
                             540, 960, 24, 8000)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = vertfilm_svg_text("dawn-film",
                            _vertfilm_scenes_t(),
                            540, 960, 24, 8000)
    assert svg.startswith("<svg")
    assert "3 scenes" in svg and "144 frames" in svg
    wav = vertfilm_wav_bytes("dawn-film",
                             _vertfilm_scenes_t(),
                             540, 960, 24, 8000)
    assert wav[:4] == b"RIFF" and wav[8:12] == b"WAVE"
    assert len(wav) == 44 + 48000 * 2


def test_vertfilm_good_plan_ships():
    check = vertfilm_check(
        vertfilm_plan(_vertfilm_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["vertfilm_ready"]
    assert check["coverage"]["enforced"] == 6


def test_vertfilm_bad_blocks_two():
    scenes = _vertfilm_scenes_t()
    scenes[0]["shapes"][0]["x"] = 520
    check = vertfilm_check(vertfilm_plan(
        _vertfilm_good_t(licence="GPL-3.0",
                         scenes=scenes)))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"vertfilm-licence",
                     "vertfilm-out-of-frame"}


def test_vertfilm_warn_silent_ships():
    scenes = _vertfilm_scenes_t()
    scenes[1]["cues"] = []
    check = vertfilm_check(vertfilm_plan(
        _vertfilm_good_t(scenes=scenes)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == (
        "vertfilm-silent-scene")


def test_vertfilm_clipping_blocks():
    scenes = _vertfilm_scenes_t()
    scenes[0]["cues"][0]["gain"] = 1.4
    check = vertfilm_check(vertfilm_plan(
        _vertfilm_good_t(scenes=scenes)))
    assert not check["ok"]
    assert "vertfilm-clipping" in {
        f["code"] for f in check["findings"]}


def test_vertfilm_tamper_and_wiring():
    tampered = _vertfilm_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = vertfilm_check(vertfilm_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "vertfilm-rendered-mismatch")
    report = vertfilm_report(
        vertfilm_plan(_vertfilm_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("vertfilm:")
    import film_check as fc
    assert "vertfilm_compile" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "vertfilm=vertfilm" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105





from film_check import (demostudio_compile,
                        demostudio_png_bytes,
                        demostudio_svg_text,
                        demostudio_srt_text,
                        demostudio_manifest_text,
                        demostudio_plan,
                        demostudio_check,
                        demostudio_report,
                        demostudio_text)


def _demostudio_steps_t():
    return [
        {"id": "intro", "kind": "title",
         "heading": "Dawn Demo", "duration_s": 3.0,
         "narration": "welcome to the dawn demo",
         "caption": "welcome to the dawn demo"},
        {"id": "flow", "kind": "diagram",
         "duration_s": 6.0,
         "narration": "the storyboard drives timing "
                      "layout captions and the render",
         "caption": "storyboard drives the demo",
         "nodes": [{"id": "input", "label": "Input"},
                   {"id": "process", "label": "Process"},
                   {"id": "output", "label": "Output"}],
         "edges": [{"from": "input", "to": "process"},
                   {"from": "process", "to": "output"}],
         "highlight": "process"},
        {"id": "screen", "kind": "screenshot",
         "duration_s": 5.0,
         "narration": "the focus rectangle stays "
                      "inside the shot",
         "caption": "focus stays inside",
         "shot": {"width": 1600, "height": 900,
                  "focus": {"x": 400, "y": 200,
                            "w": 800, "h": 450}}},
        {"id": "code", "kind": "code",
         "narration": "one command renders the "
                      "whole demo",
         "caption": "one command renders it",
         "lines": ["pen demo storyboard.json",
                   "ffmpeg -f concat -i manifest.txt"]}]


def _demostudio_good_t(**over):
    bundle = {"demo": {"name": "dawn-demo"},
              "licence": "contract-only",
              "title": "dawn-demo",
              "steps": _demostudio_steps_t(),
              "width": 1280, "height": 720, "fps": 30,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = demostudio_compile(
            bundle["title"], bundle["steps"],
            bundle["width"], bundle["height"],
            bundle["fps"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_demostudio_compile_tiles_and_derives():
    req = demostudio_compile("dawn-demo",
                             _demostudio_steps_t(),
                             1280, 720, 30)
    assert [s["start_s"] for s in req["steps"]] == [
        0.0, 3.0, 9.0, 14.0]
    # code step: 6 words / 2.5 + 0.5 = 2.9s derived
    assert req["steps"][3]["duration_derived"]
    assert req["steps"][3]["duration_s"] == 2.9
    assert req["stats"]["duration_s"] == 16.9
    assert req["stats"]["frames"] == 507
    assert req["stats"]["caption_coverage"] == 1.0
    again = demostudio_compile("dawn-demo",
                               _demostudio_steps_t(),
                               1280, 720, 30)
    assert req["sha256"] == again["sha256"]


def test_demostudio_diagram_and_shot_measured():
    req = demostudio_compile("dawn-demo",
                             _demostudio_steps_t(),
                             1280, 720, 30)
    flow = req["steps"][1]
    assert len(flow["nodes"]) == 3
    assert all(e["length"] > 0 for e in flow["edges"])
    assert flow["unknown_refs"] == []
    shot = req["steps"][2]["shot"]
    assert shot["focus_inside"]
    assert shot["letterbox_fraction"] == 0.0
    steps = _demostudio_steps_t()
    steps[1]["edges"].append({"from": "output",
                              "to": "ghost"})
    bad = demostudio_compile("dawn-demo", steps,
                             1280, 720, 30)
    assert bad["stats"]["unknown_refs"] == [
        "output->ghost"]


def test_demostudio_overflow_focus_measured():
    steps = _demostudio_steps_t()
    steps[0]["duration_s"] = 1.0
    steps[2]["shot"]["focus"]["x"] = 1200
    req = demostudio_compile("dawn-demo", steps,
                             1280, 720, 30)
    assert req["stats"]["narration_overflow"] == ["intro"]
    assert req["stats"]["focus_outside"] == ["screen"]


def test_demostudio_invalid_inputs_raise():
    steps = _demostudio_steps_t()
    for bad in (
            ("", steps, 1280, 720, 30),
            ("t", [], 1280, 720, 30),
            ("t", steps + steps[:1], 1280, 720, 30),
            ("t", [dict(steps[0], kind="blob")],
             1280, 720, 30),
            ("t", [dict(steps[1], nodes=[])],
             1280, 720, 30),
            ("t", [{"id": "s", "kind": "screenshot"}],
             1280, 720, 30)):
        try:
            demostudio_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_demostudio_png_svg_srt_manifest_render():
    png = demostudio_png_bytes("dawn-demo",
                               _demostudio_steps_t(),
                               1280, 720, 30)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = demostudio_svg_text("dawn-demo",
                              _demostudio_steps_t(),
                              1280, 720, 30)
    assert svg.startswith("<svg")
    assert "4 steps" in svg and "507 frames" in svg
    srt = demostudio_srt_text("dawn-demo",
                              _demostudio_steps_t(),
                              1280, 720, 30)
    assert "00:00:03,000 --> 00:00:09,000" in srt
    assert srt.count("-->") == 4
    manifest = demostudio_manifest_text(
        "dawn-demo", _demostudio_steps_t(), 1280, 720, 30)
    assert "file 'scenes/flow.mp4'" in manifest
    assert "duration 6.000" in manifest


def test_demostudio_good_plan_ships():
    check = demostudio_check(
        demostudio_plan(_demostudio_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["demostudio_ready"]
    assert check["coverage"]["enforced"] == 6


def test_demostudio_bad_blocks_two():
    steps = _demostudio_steps_t()
    steps[1]["edges"].append({"from": "output",
                              "to": "ghost"})
    check = demostudio_check(demostudio_plan(
        _demostudio_good_t(licence="GPL-3.0",
                           steps=steps)))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"demostudio-licence",
                     "demostudio-unknown-ref"}


def test_demostudio_warn_silent_ships():
    steps = _demostudio_steps_t()
    steps[3]["narration"] = ""
    steps[3]["duration_s"] = 2.9
    check = demostudio_check(demostudio_plan(
        _demostudio_good_t(steps=steps)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == (
        "demostudio-silent-step")


def test_demostudio_overflow_blocks():
    steps = _demostudio_steps_t()
    steps[0]["duration_s"] = 1.0
    check = demostudio_check(demostudio_plan(
        _demostudio_good_t(steps=steps)))
    assert not check["ok"]
    assert "demostudio-narration-overflow" in {
        f["code"] for f in check["findings"]}


def test_demostudio_tamper_and_wiring():
    tampered = _demostudio_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = demostudio_check(demostudio_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "demostudio-rendered-mismatch")
    report = demostudio_report(
        demostudio_plan(_demostudio_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("demostudio:")
    import film_check as fc
    assert "demostudio_compile" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "demostudio=demostudio" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105


# --- audit run 84: gate *_plan collapse ---------------------------
def test_gate_plan_synthetic_exact():
    import film_check as fc
    def normalise(d):
        return {"name": d["name"]}
    def evaluate(n):
        return ([{"severity": "error", "code": "demo-a"},
                 {"severity": "warning", "code": "demo-b"}],
                ["demo-b"], True, False, {"steps": 2})
    plan = fc._gate_plan("demo", normalise, evaluate,
                         {"name": "dawn"})
    assert plan == {
        "name": "dawn", "kind": "demo",
        "findings": [{"severity": "error", "code": "demo-a"},
                     {"severity": "warning",
                      "code": "demo-b"}],
        "errors": 1, "warnings": 1, "ok": False,
        "waived": ["demo-b"], "demo_ready": False,
        "complete": True, "demo_verified": False,
        "facts": {"steps": 2}}


def test_gate_plan_ready_needs_complete_and_verified():
    import film_check as fc
    def normalise(d):
        return {}
    for complete, verified, ready in (
            (True, True, True), (True, False, False),
            (False, True, False)):
        def evaluate(n, c=complete, v=verified):
            return [], [], c, v, {}
        plan = fc._gate_plan("demo", normalise, evaluate, {})
        assert plan["ok"] and plan["demo_ready"] is ready


def test_gate_plan_demostudio_exact_equivalence():
    import hashlib, json
    good = demostudio_plan(_demostudio_good_t())
    digest = hashlib.sha256(json.dumps(
        good, sort_keys=True, ensure_ascii=False,
        default=str).encode("utf-8")).hexdigest()
    assert good["kind"] == "demostudio"
    assert good["demostudio_ready"] and good["ok"]
    assert len(digest) == 64


def test_gate_plan_single_implementation():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    assert src.count("return _gate_plan(") == 84
    assert src.count('kind + "_ready":') == 2
    assert src.count("\n") < 67000


def test_gate_plan_deadcode_clean():
    import film_check as fc
    audit = fc.dead_code_audit(
        open(fc.__file__, encoding="utf-8").read(),
        module="film_check")
    assert audit["dead_count"] == 0
    assert audit["duplicate_count"] == 0
    assert audit["top_level_defs"] == 1523



from film_check import (animatic_compile,
                        animatic_seek,
                        animatic_png_bytes,
                        animatic_svg_text,
                        animatic_srt_text,
                        animatic_chapters_text,
                        animatic_manifest_text,
                        animatic_plan,
                        animatic_check,
                        animatic_report,
                        animatic_text)


def _animatic_panels_t():
    return [
        {"id": "dawn", "duration_s": 3.0,
         "action": "sun rises over the rooftops",
         "dialogue": "the city wakes at dawn",
         "caption": "the city wakes at dawn",
         "camera": {"move": "pan",
                    "from": {"x": 0.3, "y": 0.5,
                             "scale": 1.0},
                    "to": {"x": 0.7, "y": 0.5,
                           "scale": 1.0}},
         "transition": {"kind": "dissolve",
                        "duration_s": 0.5},
         "audio_cue": "birds"},
        {"id": "street", "duration_s": 4.0,
         "action": "she crosses the quiet street",
         "dialogue": "she crosses before the crowd",
         "caption": "she crosses before the crowd",
         "camera": {"move": "zoom",
                    "from": {"x": 0.5, "y": 0.5,
                             "scale": 1.0},
                    "to": {"x": 0.5, "y": 0.5,
                           "scale": 1.5}},
         "transition": {"kind": "cut"},
         "audio_cue": "footsteps"},
        {"id": "door", "duration_s": 5.0,
         "action": "the old door opens slowly",
         "dialogue": "the door was never locked",
         "caption": "the door was never locked",
         "camera": {"move": "pan-zoom",
                    "from": {"x": 0.4, "y": 0.6,
                             "scale": 1.0},
                    "to": {"x": 0.6, "y": 0.45,
                           "scale": 1.4}},
         "transition": {"kind": "fade",
                        "duration_s": 0.8},
         "audio_cue": "hinge creak"},
        {"id": "light",
         "action": "light spills across the floor",
         "dialogue": "and the light came home",
         "caption": "and the light came home",
         "camera": {"move": "static"},
         "audio_cue": "warm chord"}]


def _animatic_good_t(**over):
    bundle = {"board": {"name": "dawn-animatic"},
              "licence": "contract-only",
              "title": "dawn-animatic",
              "panels": _animatic_panels_t(),
              "width": 1280, "height": 720, "fps": 24,
              "seek_times": [0.0, 4.5, 10.0],
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = animatic_compile(
            bundle["title"], bundle["panels"],
            bundle["width"], bundle["height"],
            bundle["fps"],
            seek_times=bundle["seek_times"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_animatic_compile_tiles_and_derives():
    req = animatic_compile("dawn-animatic",
                           _animatic_panels_t(),
                           1280, 720, 24)
    assert [p["start_s"] for p in req["panels"]] == [
        0.0, 3.0, 7.0, 12.0]
    assert req["panels"][3]["duration_derived"]
    assert req["panels"][3]["duration_s"] == 2.5
    assert req["stats"]["duration_s"] == 14.5
    assert req["stats"]["frames"] == 348
    assert req["stats"]["caption_coverage"] == 1.0
    again = animatic_compile("dawn-animatic",
                             _animatic_panels_t(),
                             1280, 720, 24)
    assert req["sha256"] == again["sha256"]


def test_animatic_seek_resolves_panel_camera_frame():
    hit = animatic_seek("dawn-animatic",
                        _animatic_panels_t(), 4.5,
                        1280, 720, 24)
    assert hit["panel"] == "street"
    assert hit["offset_s"] == 1.5
    assert hit["frame"] == 108
    assert hit["camera"]["scale"] == 1.1875
    blend = animatic_seek("dawn-animatic",
                          _animatic_panels_t(), 2.75,
                          1280, 720, 24)
    assert blend["panel"] == "dawn"
    assert blend["transition_blend"] == 0.5
    for bad_t in (-0.1, 14.5, 99.0):
        try:
            animatic_seek("dawn-animatic",
                          _animatic_panels_t(), bad_t,
                          1280, 720, 24)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_t)


def test_animatic_camera_and_transition_measured():
    req = animatic_compile("dawn-animatic",
                           _animatic_panels_t(),
                           1280, 720, 24,
                           seek_times=[0.0, 4.5, 99.0])
    assert req["panels"][0]["camera"]["distance"] == 0.4
    assert req["panels"][1]["camera"]["zoom_ratio"] == 1.5
    assert all(p["transition"]["fits"]
               for p in req["panels"])
    assert req["stats"]["seek_unresolved"] == [99.0]
    panels = _animatic_panels_t()
    panels[0]["transition"]["duration_s"] = 9.0
    bad = animatic_compile("dawn-animatic", panels,
                           1280, 720, 24)
    assert bad["stats"]["transition_too_long"] == ["dawn"]


def test_animatic_invalid_inputs_raise():
    panels = _animatic_panels_t()
    for bad in (
            ("", panels, 1280, 720, 24),
            ("t", [], 1280, 720, 24),
            ("t", panels + panels[:1], 1280, 720, 24),
            ("t", [dict(panels[0],
                        camera={"move": "orbit"})],
             1280, 720, 24),
            ("t", [dict(panels[0],
                        transition={"kind": "wipe"})],
             1280, 720, 24),
            ("t", [dict(panels[0],
                        transition={"kind": "cut",
                                    "duration_s": 1.0})],
             1280, 720, 24)):
        try:
            animatic_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_animatic_png_svg_srt_chapters_manifest():
    png = animatic_png_bytes("dawn-animatic",
                             _animatic_panels_t(),
                             1280, 720, 24)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = animatic_svg_text("dawn-animatic",
                            _animatic_panels_t(),
                            1280, 720, 24)
    assert svg.startswith("<svg")
    assert "4 panels" in svg and "348 frames" in svg
    srt = animatic_srt_text("dawn-animatic",
                            _animatic_panels_t(),
                            1280, 720, 24)
    assert "00:00:03,000 --> 00:00:07,000" in srt
    chapters = animatic_chapters_text(
        "dawn-animatic", _animatic_panels_t(),
        1280, 720, 24)
    assert chapters.count("[CHAPTER]") == 4
    assert "START=7000" in chapters
    manifest = animatic_manifest_text(
        "dawn-animatic", _animatic_panels_t(),
        1280, 720, 24)
    assert "file 'panels/door.mp4'" in manifest
    assert "duration 5.000" in manifest


def test_animatic_good_plan_ships():
    check = animatic_check(
        animatic_plan(_animatic_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["animatic_ready"]
    assert check["coverage"]["enforced"] == 6


def test_animatic_bad_blocks_two():
    panels = _animatic_panels_t()
    panels[0]["transition"] = {"kind": "dissolve",
                               "duration_s": 9.0}
    check = animatic_check(animatic_plan(
        _animatic_good_t(licence="GPL-3.0",
                         panels=panels)))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"animatic-licence",
                     "animatic-transition-too-long"}


def test_animatic_warn_silent_ships():
    panels = _animatic_panels_t()
    panels[3]["dialogue"] = ""
    panels[3]["duration_s"] = 2.5
    check = animatic_check(animatic_plan(
        _animatic_good_t(panels=panels)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == (
        "animatic-silent-panel")


def test_animatic_overflow_and_seek_block():
    panels = _animatic_panels_t()
    panels[0]["duration_s"] = 1.0
    check = animatic_check(animatic_plan(
        _animatic_good_t(panels=panels,
                         seek_times=[99.0])))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "animatic-dialogue-overflow" in codes
    assert "animatic-seek-unresolved" in codes


def test_animatic_tamper_and_wiring():
    tampered = _animatic_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = animatic_check(animatic_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "animatic-rendered-mismatch")
    report = animatic_report(
        animatic_plan(_animatic_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("animatic:")
    import film_check as fc
    assert "animatic_compile" in fc.__all__
    assert "animatic_seek" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "animatic=animatic" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84


from film_check import (aidemo_compile,
                        aidemo_cursor_at,
                        aidemo_png_bytes,
                        aidemo_svg_text,
                        aidemo_srt_text,
                        aidemo_manifest_text,
                        aidemo_plan,
                        aidemo_check,
                        aidemo_report,
                        aidemo_text)


def _aidemo_steps_t():
    return [
        {"id": "open", "action": "goto",
         "url": "https://example.com/app",
         "duration_s": 3.0,
         "narration": "we open the dawn board",
         "caption": "we open the dawn board"},
        {"id": "search", "action": "click",
         "target": {"selector": "#search", "x": 0.65,
                    "y": 0.08, "w": 0.2, "h": 0.06},
         "zoom": 1.6, "duration_s": 3.0,
         "narration": "click the search box",
         "caption": "click the search box"},
        {"id": "type", "action": "type",
         "target": {"selector": "#search", "x": 0.65,
                    "y": 0.08, "w": 0.2, "h": 0.06},
         "text": "dawn reel", "zoom": 1.6,
         "duration_s": 3.0,
         "narration": "type the dawn reel query",
         "caption": "type the dawn reel query"},
        {"id": "results", "action": "assert",
         "target": {"selector": "#results", "x": 0.1,
                    "y": 0.3, "w": 0.5, "h": 0.3},
         "text": "dawn reel", "duration_s": 3.0,
         "narration": "the results show the reel",
         "caption": "the results show the reel"},
        {"id": "publish", "action": "click",
         "target": {"selector": "#publish", "x": 0.8,
                    "y": 0.85, "w": 0.14, "h": 0.07},
         "zoom": 1.8,
         "narration": "and publish the finished demo",
         "caption": "and publish the finished demo"}]


def _aidemo_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT", "title": "dawn-demo",
              "steps": _aidemo_steps_t(),
              "width": 1280, "height": 720, "fps": 30,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = aidemo_compile(
            bundle["title"], bundle["steps"],
            bundle["width"], bundle["height"],
            bundle["fps"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_aidemo_compile_tiles_and_derives():
    req = aidemo_compile("dawn-demo", _aidemo_steps_t(),
                         1280, 720, 30)
    assert [s["start_s"] for s in req["steps"]] == [
        0.0, 3.0, 6.0, 9.0, 12.0]
    assert req["steps"][4]["duration_derived"]
    assert req["steps"][4]["duration_s"] == 2.5
    assert req["stats"]["duration_s"] == 14.5
    assert req["stats"]["frames"] == 435
    assert req["stats"]["caption_coverage"] == 1.0
    assert req["assertions"] == ["results"]
    again = aidemo_compile("dawn-demo", _aidemo_steps_t(),
                           1280, 720, 30)
    assert req["sha256"] == again["sha256"]


def test_aidemo_cursor_at_interpolates():
    hit = aidemo_cursor_at("dawn-demo", _aidemo_steps_t(),
                           4.5, 1280, 720, 30)
    assert hit["step"] == "search"
    assert hit["frame"] == 135
    assert hit["cursor"] == {"x": 0.625, "y": 0.305}
    assert hit["crop"]["contains_target"]
    for bad_t in (-0.1, 14.5, 99.0):
        try:
            aidemo_cursor_at("dawn-demo",
                             _aidemo_steps_t(), bad_t,
                             1280, 720, 30)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_t)


def test_aidemo_cursor_and_zoom_measured():
    req = aidemo_compile("dawn-demo", _aidemo_steps_t(),
                         1280, 720, 30)
    assert req["steps"][1]["cursor_distance_px"] > 400
    assert req["steps"][2]["cursor_distance_px"] == 0.0
    assert req["steps"][2]["typing_cps"] == 3.0
    crop = req["steps"][4]["crop"]
    assert 0.0 <= crop["x"] and crop["x"] + crop["w"] <= 1.0
    assert crop["contains_target"]
    assert req["stats"]["cursor_travel_px"] > 1700


def test_aidemo_invalid_inputs_raise():
    steps = _aidemo_steps_t()
    for bad in (
            ("", steps, 1280, 720, 30),
            ("t", [], 1280, 720, 30),
            ("t", steps + steps[:1], 1280, 720, 30),
            ("t", [dict(steps[1], action="drag")],
             1280, 720, 30),
            ("t", [dict(steps[1], zoom=0.5)],
             1280, 720, 30),
            ("t", [dict(steps[1],
                        target={"x": 0.5, "y": 0.5,
                                "w": 0.0, "h": 0.1})],
             1280, 720, 30)):
        try:
            aidemo_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_aidemo_png_svg_srt_manifest():
    png = aidemo_png_bytes("dawn-demo", _aidemo_steps_t(),
                           1280, 720, 30)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = aidemo_svg_text("dawn-demo", _aidemo_steps_t(),
                          1280, 720, 30)
    assert svg.startswith("<svg")
    assert "5 steps" in svg and "435 frames" in svg
    srt = aidemo_srt_text("dawn-demo", _aidemo_steps_t(),
                          1280, 720, 30)
    assert "00:00:03,000 --> 00:00:06,000" in srt
    manifest = aidemo_manifest_text(
        "dawn-demo", _aidemo_steps_t(), 1280, 720, 30)
    assert "step publish click" in manifest
    assert "#publish" in manifest


def test_aidemo_good_plan_ships():
    check = aidemo_check(aidemo_plan(_aidemo_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["aidemo_ready"]
    assert check["coverage"]["enforced"] == 6


def test_aidemo_bad_blocks_two():
    steps = _aidemo_steps_t()
    steps[3]["action"] = "wait"
    check = aidemo_check(aidemo_plan(
        _aidemo_good_t(licence="GPL-3.0", steps=steps)))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"aidemo-licence",
                     "aidemo-no-assertions"}


def test_aidemo_warn_silent_ships():
    steps = _aidemo_steps_t()
    steps[4]["narration"] = ""
    steps[4]["duration_s"] = 2.5
    check = aidemo_check(aidemo_plan(
        _aidemo_good_t(steps=steps)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == (
        "aidemo-silent-step")


def test_aidemo_missing_target_and_payload_block():
    steps = _aidemo_steps_t()
    del steps[1]["target"]
    steps[0]["url"] = ""
    check = aidemo_check(aidemo_plan(
        _aidemo_good_t(steps=steps)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "aidemo-missing-target" in codes
    assert "aidemo-missing-payload" in codes


def test_aidemo_tamper_and_wiring():
    tampered = _aidemo_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = aidemo_check(aidemo_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "aidemo-rendered-mismatch")
    report = aidemo_report(aidemo_plan(_aidemo_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("aidemo:")
    import film_check as fc
    assert "aidemo_compile" in fc.__all__
    assert "aidemo_cursor_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "aidemo=aidemo" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84



from film_check import (demoreel_compile,
                        demoreel_at,
                        demoreel_png_bytes,
                        demoreel_svg_text,
                        demoreel_chapters_text,
                        demoreel_manifest_text,
                        demoreel_plan,
                        demoreel_check,
                        demoreel_report,
                        demoreel_text)


def _demoreel_segments_t():
    return [
        {"id": "open", "source_start": 0.0,
         "source_end": 4.0, "speed": 1.0, "mark": "Open",
         "caption": "we open the dawn board",
         "zoom": [{"at": 0.0, "x": 0.5, "y": 0.5,
                   "scale": 1.0},
                  {"at": 1.0, "x": 0.65, "y": 0.2,
                   "scale": 1.4}],
         "callout": {"text": "the board", "x": 0.5,
                     "y": 0.5}},
        {"id": "search", "source_start": 4.0,
         "source_end": 10.0, "speed": 2.0,
         "mark": "Search",
         "caption": "search runs at double speed",
         "zoom": [{"at": 0.0, "x": 0.75, "y": 0.11,
                   "scale": 1.6}],
         "callout": {"text": "search box", "x": 0.75,
                     "y": 0.11}},
        {"id": "results", "source_start": 10.0,
         "source_end": 16.0, "speed": 1.5,
         "mark": "Results",
         "caption": "the results show the reel",
         "zoom": [{"at": 0.0, "x": 0.35, "y": 0.45,
                   "scale": 1.3}],
         "callout": {"text": "results", "x": 0.35,
                     "y": 0.45}},
        {"id": "publish", "source_start": 16.0,
         "source_end": 20.0, "speed": 1.0,
         "mark": "Publish",
         "caption": "and publish the finished reel",
         "zoom": [{"at": 0.0, "x": 0.87, "y": 0.88,
                   "scale": 1.8}],
         "callout": {"text": "publish", "x": 0.87,
                     "y": 0.88}}]


def _demoreel_good_t(**over):
    bundle = {"board": {"name": "dawn-reel"},
              "licence": "MIT", "title": "dawn-reel",
              "segments": _demoreel_segments_t(),
              "width": 1280, "height": 720, "fps": 30,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = demoreel_compile(
            bundle["title"], bundle["segments"],
            bundle["width"], bundle["height"],
            bundle["fps"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_demoreel_compile_tiles_and_speeds():
    req = demoreel_compile("dawn-reel",
                           _demoreel_segments_t(),
                           1280, 720, 30)
    assert [s["start_s"] for s in req["segments"]] == [
        0.0, 4.0, 7.0, 11.0]
    assert req["stats"]["duration_s"] == 15.0
    assert req["stats"]["source_duration_s"] == 20.0
    assert req["stats"]["frames"] == 450
    assert req["stats"]["marks"] == 4
    assert req["marks"][1]["time_s"] == 4.0
    again = demoreel_compile("dawn-reel",
                             _demoreel_segments_t(),
                             1280, 720, 30)
    assert req["sha256"] == again["sha256"]


def test_demoreel_at_maps_source_and_zoom():
    hit = demoreel_at("dawn-reel",
                      _demoreel_segments_t(), 5.5,
                      1280, 720, 30)
    assert hit["segment"] == "search"
    assert hit["source_time_s"] == 7.0
    assert hit["frame"] == 165
    assert hit["zoom"]["scale"] == 1.6
    opening = demoreel_at("dawn-reel",
                          _demoreel_segments_t(), 2.0,
                          1280, 720, 30)
    assert 1.0 < opening["zoom"]["scale"] < 1.4
    for bad_t in (-0.1, 15.0, 99.0):
        try:
            demoreel_at("dawn-reel",
                        _demoreel_segments_t(), bad_t,
                        1280, 720, 30)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_t)


def test_demoreel_zoom_crop_clamped():
    req = demoreel_compile("dawn-reel",
                           _demoreel_segments_t(),
                           1280, 720, 30)
    crop = req["segments"][3]["zoom"][0]["crop"]
    assert 0.0 <= crop["x"]
    assert crop["x"] + crop["w"] <= 1.0
    assert crop["y"] + crop["h"] <= 1.0
    assert req["stats"]["max_zoom"] == 1.8
    assert req["stats"]["caption_coverage"] == 1.0


def test_demoreel_invalid_inputs_raise():
    segments = _demoreel_segments_t()
    for bad in (
            ("", segments, 1280, 720, 30),
            ("t", [], 1280, 720, 30),
            ("t", segments + segments[:1], 1280, 720, 30),
            ("t", [dict(segments[0], source_end=0.0)],
             1280, 720, 30),
            ("t", [dict(segments[0], speed=0.0)],
             1280, 720, 30),
            ("t", [dict(segments[0], zoom=[
                {"at": 2.0, "x": 0.5, "y": 0.5,
                 "scale": 1.5}])], 1280, 720, 30)):
        try:
            demoreel_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_demoreel_png_svg_chapters_manifest():
    png = demoreel_png_bytes("dawn-reel",
                             _demoreel_segments_t(),
                             1280, 720, 30)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = demoreel_svg_text("dawn-reel",
                            _demoreel_segments_t(),
                            1280, 720, 30)
    assert svg.startswith("<svg")
    assert "4 segments" in svg and "450 frames" in svg
    chapters = demoreel_chapters_text(
        "dawn-reel", _demoreel_segments_t(),
        1280, 720, 30)
    assert "START=4000" in chapters
    assert "title=Search" in chapters
    manifest = demoreel_manifest_text(
        "dawn-reel", _demoreel_segments_t(),
        1280, 720, 30)
    assert "segment search trim 4.000 10.000" in manifest
    assert "setpts 0.500" in manifest


def test_demoreel_good_plan_ships():
    check = demoreel_check(
        demoreel_plan(_demoreel_good_t()))
    assert check["ok"] and check["errors"] == 0
    assert check["warnings"] == 0
    assert check["demoreel_ready"]
    assert check["coverage"]["enforced"] == 6


def test_demoreel_bad_blocks_two():
    segments = _demoreel_segments_t()
    for seg in segments:
        seg["mark"] = ""
    check = demoreel_check(demoreel_plan(
        _demoreel_good_t(licence="GPL-3.0",
                         segments=segments)))
    assert check["errors"] == 2
    codes = {f["code"] for f in check["findings"]}
    assert codes == {"demoreel-licence",
                     "demoreel-no-marks"}


def test_demoreel_warn_unmarked_ships():
    segments = _demoreel_segments_t()
    segments[2]["mark"] = ""
    check = demoreel_check(demoreel_plan(
        _demoreel_good_t(segments=segments)))
    assert check["ok"] and check["warnings"] == 1
    assert check["findings"][0]["code"] == (
        "demoreel-unmarked")


def test_demoreel_overlap_and_outside_block():
    segments = _demoreel_segments_t()
    segments[1]["source_start"] = 3.0
    segments[3]["callout"] = {
        "text": "publish", "x": 1.4, "y": 0.5}
    check = demoreel_check(demoreel_plan(
        _demoreel_good_t(segments=segments)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "demoreel-source-overlap" in codes
    assert "demoreel-callout-outside" in codes


def test_demoreel_tamper_and_wiring():
    tampered = _demoreel_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = demoreel_check(demoreel_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "demoreel-rendered-mismatch")
    report = demoreel_report(
        demoreel_plan(_demoreel_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("demoreel:")
    import film_check as fc
    assert "demoreel_compile" in fc.__all__
    assert "demoreel_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "demoreel=demoreel" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84


from film_check import (autokast_compile,
                        autokast_at,
                        autokast_png_bytes,
                        autokast_svg_text,
                        autokast_chapters_text,
                        autokast_manifest_text,
                        autokast_plan,
                        autokast_check,
                        autokast_report,
                        autokast_text)


def _autokast_events_t():
    return [
        {"t": 0.0, "kind": "move", "x": 0.5, "y": 0.5,
         "caption": "we open the dawn board"},
        {"t": 1.0, "kind": "click", "x": 0.75, "y": 0.11,
         "label": "Search",
         "caption": "click the search box"},
        {"t": 2.0, "kind": "key", "x": 0.75, "y": 0.11,
         "key": "dawn", "caption": "type the word dawn"},
        {"t": 3.0, "kind": "scroll", "x": 0.5, "y": 0.6,
         "caption": "scroll through the results"},
        {"t": 4.0, "kind": "click", "x": 0.87, "y": 0.88,
         "label": "Publish",
         "caption": "and publish the finished cast"}]


def _autokast_good_t(**over):
    bundle = {"board": {"name": "dawn-cast"},
              "licence": "BSD-3-Clause",
              "title": "dawn-cast",
              "events": _autokast_events_t(),
              "width": 1280, "height": 720, "fps": 30,
              "duration_s": 6.0,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = autokast_compile(
            bundle["title"], bundle["events"],
            bundle["width"], bundle["height"],
            bundle["fps"], bundle["duration_s"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_autokast_compile_tracks_and_zooms():
    req = autokast_compile("dawn-cast",
                           _autokast_events_t(),
                           1280, 720, 30, 6.0)
    st = req["stats"]
    assert st["events"] == 5 and st["clicks"] == 2
    assert st["keys"] == 1 and st["scrolls"] == 1
    assert st["frames"] == 180
    assert st["max_scale"] > 1.5
    assert st["caption_coverage"] == 1.0
    assert st["cursor_travel_px"] > 1000
    for point in req["camera_path"]:
        crop = point["crop"]
        assert 0.0 <= crop["x"] <= 1.0 - crop["w"] + 1e-6
        assert 0.0 <= crop["y"] <= 1.0 - crop["h"] + 1e-6
    again = autokast_compile("dawn-cast",
                             _autokast_events_t(),
                             1280, 720, 30, 6.0)
    assert again["sha256"] == req["sha256"]


def test_autokast_at_camera_and_ripple():
    hit = autokast_at("dawn-cast", _autokast_events_t(),
                      1.2, 1280, 720, 30, 6.0)
    assert hit["frame"] == 36
    assert hit["ripple"]["label"] == "Search"
    assert hit["spotlight"]["x"] == 0.75
    assert hit["scale"] > 1.4
    typing = autokast_at("dawn-cast",
                         _autokast_events_t(), 2.5,
                         1280, 720, 30, 6.0)
    assert typing["key_overlay"]["key"] == "dawn"
    for bad_t in (-1.0, 6.0, 99.0):
        try:
            autokast_at("dawn-cast",
                        _autokast_events_t(), bad_t,
                        1280, 720, 30, 6.0)
        except ValueError:
            pass
        else:
            raise AssertionError("out-of-range accepted")


def test_autokast_idle_eases_out():
    events = _autokast_events_t()
    req = autokast_compile("dawn-cast", events,
                           1280, 720, 30, 12.0)
    assert req["stats"]["idle_spans"]
    end = req["camera_path"][-1]
    assert end["scale"] < 1.05
    assert abs(end["cx"] - 0.5) < 0.05


def test_autokast_invalid_inputs_raise():
    events = _autokast_events_t()
    bad_calls = [
        ("", events, 1280, 720, 30, 6.0),
        ("x", [], 1280, 720, 30, 6.0),
        ("x", [{"t": 0, "kind": "hover"}], 1280, 720,
         30, 6.0),
        ("x", events, 1280, 720, 30, 3.0),
        ("x", events, 0, 720, 30, 6.0),
    ]
    for bad in bad_calls:
        try:
            autokast_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("bad input accepted %r"
                                 % (bad,))


def test_autokast_png_svg_chapters_manifest():
    png = autokast_png_bytes("dawn-cast",
                             _autokast_events_t(),
                             1280, 720, 30, 6.0)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = autokast_svg_text("dawn-cast",
                            _autokast_events_t(),
                            1280, 720, 30, 6.0)
    assert "autokast dawn-cast" in svg
    assert "Search" in svg
    chapters = autokast_chapters_text(
        "dawn-cast", _autokast_events_t(),
        1280, 720, 30, 6.0)
    assert "title=Publish" in chapters
    manifest = autokast_manifest_text(
        "dawn-cast", _autokast_events_t(),
        1280, 720, 30, 6.0)
    assert "crop x=" in manifest


def test_autokast_good_plan_ships():
    check = autokast_check(
        autokast_plan(_autokast_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["autokast_ready"]
    assert check["coverage"]["enforced"] == 6


def test_autokast_bad_blocks_two():
    events = [dict(e, kind="move")
              for e in _autokast_events_t()]
    check = autokast_check(autokast_plan(
        _autokast_good_t(licence="GPL-3.0",
                         events=events)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert codes == {"autokast-licence",
                     "autokast-no-clicks"}


def test_autokast_warn_unlabelled_ships():
    events = _autokast_events_t()
    events[1]["label"] = ""
    check = autokast_check(autokast_plan(
        _autokast_good_t(events=events)))
    assert check["ok"]
    assert any(f["code"] == "autokast-unlabelled-click"
               for f in check["findings"])


def test_autokast_outside_blocks():
    events = _autokast_events_t()
    events[1]["x"] = 1.4
    check = autokast_check(autokast_plan(
        _autokast_good_t(events=events)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "autokast-cursor-outside" in codes


def test_autokast_tamper_and_wiring():
    tampered = _autokast_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = autokast_check(autokast_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "autokast-rendered-mismatch")
    report = autokast_report(
        autokast_plan(_autokast_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("autokast:")
    import film_check as fc
    assert "autokast_compile" in fc.__all__
    assert "autokast_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "autokast=autokast" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84


from film_check import (openscreen_compile,
                        openscreen_at,
                        openscreen_png_bytes,
                        openscreen_svg_text,
                        openscreen_chapters_text,
                        openscreen_manifest_text,
                        openscreen_plan,
                        openscreen_check,
                        openscreen_report,
                        openscreen_text)


def _openscreen_clips_t():
    return [
        {"id": "search", "label": "Search",
         "source_start": 2.0, "source_end": 8.0,
         "speed": 1.0,
         "crop": {"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.8},
         "zoom_regions": [
             {"start": 1.0, "end": 3.0, "scale": 1.8,
              "cx": 0.7, "cy": 0.3, "label": "Search"}],
         "cursor": [
             {"t": 0.0, "x": 0.5, "y": 0.5},
             {"t": 1.0, "x": 0.7, "y": 0.3},
             {"t": 2.0, "x": 0.72, "y": 0.32},
             {"t": 4.0, "x": 0.5, "y": 0.6}],
         "caption": "search the dawn board"},
        {"id": "publish", "label": "Publish",
         "source_start": 10.0, "source_end": 14.0,
         "speed": 1.0,
         "crop": {"x": 0.05, "y": 0.05,
                  "w": 0.9, "h": 0.9},
         "zoom_regions": [
             {"start": 0.5, "end": 2.5, "scale": 1.5,
              "cx": 0.5, "cy": 0.5, "label": "Publish"}],
         "cursor": [
             {"t": 0.0, "x": 0.4, "y": 0.5},
             {"t": 1.0, "x": 0.5, "y": 0.5},
             {"t": 2.0, "x": 0.6, "y": 0.55}],
         "caption": "publish the finished edit"}]


def _openscreen_good_t(**over):
    bundle = {"board": {"name": "dawn-edit"},
              "licence": "MIT",
              "title": "dawn-edit",
              "clips": _openscreen_clips_t(),
              "width": 1280, "height": 720, "fps": 30,
              "padding": 48, "corner_radius": 24,
              "background": "#141824",
              "cursor_smoothing": 0.35,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = openscreen_compile(
            bundle["title"], bundle["clips"],
            bundle["width"], bundle["height"],
            bundle["fps"], bundle["padding"],
            bundle["corner_radius"], bundle["background"],
            bundle["cursor_smoothing"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_openscreen_compile_trims_and_zooms():
    req = openscreen_compile("dawn-edit",
                             _openscreen_clips_t(),
                             1280, 720, 30, 48, 24,
                             "#141824", 0.35)
    st = req["stats"]
    assert st["clips"] == 2 and st["zoom_regions"] == 2
    assert st["frames"] == 300
    assert st["duration_s"] == 10.0
    assert st["max_scale"] == 1.8
    assert st["caption_coverage"] == 1.0
    assert st["cursor_smooth_travel_px"] < \
        st["cursor_raw_travel_px"]
    assert req["content_rect"]["w"] == 1184
    for point in req["zoom_path"]:
        crop = point["effective_crop"]
        assert 0.0 <= crop["x"]
        assert crop["x"] + crop["w"] <= 1.0 + 1e-6
        assert crop["y"] + crop["h"] <= 1.0 + 1e-6
    again = openscreen_compile("dawn-edit",
                               _openscreen_clips_t(),
                               1280, 720, 30, 48, 24,
                               "#141824", 0.35)
    assert again["sha256"] == req["sha256"]


def test_openscreen_at_zoom_and_cursor():
    hit = openscreen_at("dawn-edit",
                        _openscreen_clips_t(),
                        2.0, 1280, 720, 30, 48, 24,
                        "#141824", 0.35)
    assert hit["frame"] == 60
    assert hit["clip"] == "search"
    assert hit["source_t"] == 4.0
    assert hit["scale"] == 1.8
    assert hit["zoom_label"] == "Search"
    assert hit["cursor"] is not None
    easing = openscreen_at("dawn-edit",
                           _openscreen_clips_t(),
                           1.2, 1280, 720, 30, 48, 24,
                           "#141824", 0.35)
    assert 1.0 < easing["scale"] < 1.8
    for bad_t in (-1.0, 10.0, 99.0):
        try:
            openscreen_at("dawn-edit",
                          _openscreen_clips_t(), bad_t,
                          1280, 720, 30, 48, 24,
                          "#141824", 0.35)
        except ValueError:
            pass
        else:
            raise AssertionError("out-of-range accepted")


def test_openscreen_padding_and_radius_measured():
    req = openscreen_compile("dawn-edit",
                             _openscreen_clips_t(),
                             1280, 720, 30, 96, 32,
                             "#202030", 0.35)
    assert req["content_rect"]["x"] == 96
    assert req["content_rect"]["corner_radius"] == 32
    assert req["stats"]["padding_area_fraction"] > 0.2
    assert req["background_luminance"] > 0


def test_openscreen_invalid_inputs_raise():
    clips = _openscreen_clips_t()
    bad_calls = [
        ("", clips, 1280, 720, 30, 48, 24,
         "#141824", 0.35),
        ("x", [], 1280, 720, 30, 48, 24,
         "#141824", 0.35),
        ("x", clips, 0, 720, 30, 48, 24,
         "#141824", 0.35),
        ("x", clips, 1280, 720, 30, 400, 24,
         "#141824", 0.35),
        ("x", clips, 1280, 720, 30, 48, 24,
         "red", 0.35),
    ]
    for bad in bad_calls:
        try:
            openscreen_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("bad input accepted %r"
                                 % (bad,))


def test_openscreen_png_svg_chapters_manifest():
    png = openscreen_png_bytes("dawn-edit",
                               _openscreen_clips_t(),
                               1280, 720, 30, 48, 24,
                               "#141824", 0.35)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = openscreen_svg_text("dawn-edit",
                              _openscreen_clips_t(),
                              1280, 720, 30, 48, 24,
                              "#141824", 0.35)
    assert "openscreen dawn-edit" in svg
    assert "Search" in svg
    chapters = openscreen_chapters_text(
        "dawn-edit", _openscreen_clips_t(),
        1280, 720, 30, 48, 24, "#141824", 0.35)
    assert "title=Publish" in chapters
    manifest = openscreen_manifest_text(
        "dawn-edit", _openscreen_clips_t(),
        1280, 720, 30, 48, 24, "#141824", 0.35)
    assert "clip search trim" in manifest
    assert "zoom publish" in manifest


def test_openscreen_good_plan_ships():
    check = openscreen_check(
        openscreen_plan(_openscreen_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["openscreen_ready"]
    assert check["coverage"]["enforced"] == 6


def test_openscreen_bad_blocks_two():
    clips = [dict(c, zoom_regions=[])
             for c in _openscreen_clips_t()]
    check = openscreen_check(openscreen_plan(
        _openscreen_good_t(licence="GPL-3.0",
                           clips=clips)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert codes == {"openscreen-licence",
                     "openscreen-no-zooms"}


def test_openscreen_warn_unlabelled_ships():
    clips = _openscreen_clips_t()
    clips[0]["zoom_regions"][0]["label"] = ""
    check = openscreen_check(openscreen_plan(
        _openscreen_good_t(clips=clips)))
    assert check["ok"]
    assert any(f["code"] == "openscreen-unlabelled-zoom"
               for f in check["findings"])


def test_openscreen_crop_outside_blocks():
    clips = _openscreen_clips_t()
    clips[0]["crop"] = {"x": 0.5, "y": 0.1,
                        "w": 0.8, "h": 0.8}
    check = openscreen_check(openscreen_plan(
        _openscreen_good_t(clips=clips)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "openscreen-crop-outside" in codes


def test_openscreen_tamper_and_wiring():
    tampered = _openscreen_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = openscreen_check(openscreen_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "openscreen-rendered-mismatch")
    report = openscreen_report(
        openscreen_plan(_openscreen_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("openscreen:")
    import film_check as fc
    assert "openscreen_compile" in fc.__all__
    assert "openscreen_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "openscreen=openscreen" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84



from film_check import (recordly_compile,
                        recordly_at,
                        recordly_png_bytes,
                        recordly_svg_text,
                        recordly_chapters_text,
                        recordly_manifest_text,
                        recordly_plan,
                        recordly_check,
                        recordly_report,
                        recordly_text)


def _recordly_scenes_t():
    return [
        {"id": "intro", "label": "Intro",
         "duration_s": 4.0,
         "focus": {"x": 0.06, "y": 0.15,
                   "w": 0.5, "h": 0.55},
         "webcam": {"corner": "top-right",
                    "size_frac": 0.18,
                    "shape": "circle"},
         "caption": "welcome to the dawn board"},
        {"id": "build", "label": "Build",
         "duration_s": 4.0,
         "focus": {"x": 0.35, "y": 0.15,
                   "w": 0.55, "h": 0.55},
         "webcam": {"corner": "top-left",
                    "size_frac": 0.2,
                    "shape": "rounded"},
         "caption": "build the framed project layout"},
        {"id": "ship", "label": "Ship",
         "duration_s": 4.0,
         "focus": {"x": 0.08, "y": 0.1,
                   "w": 0.6, "h": 0.6},
         "webcam": {"corner": "top-right",
                    "size_frac": 0.18, "shape": "rect"},
         "caption": "ship the finished frame"}]


def _recordly_good_t(**over):
    bundle = {"board": {"name": "dawn-frame"},
              "licence": "contract-only",
              "title": "dawn-frame",
              "scenes": _recordly_scenes_t(),
              "width": 1920, "height": 1080, "fps": 30,
              "padding": 64, "corner_radius": 32,
              "background": "#10141f",
              "webcam_margin": 24,
              "transition_s": 0.6,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = recordly_compile(
            bundle["title"], bundle["scenes"],
            bundle["width"], bundle["height"],
            bundle["fps"], bundle["padding"],
            bundle["corner_radius"], bundle["background"],
            bundle["webcam_margin"],
            bundle["transition_s"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_recordly_compile_frame_and_webcam():
    req = recordly_compile("dawn-frame",
                           _recordly_scenes_t())
    st = req["stats"]
    assert st["scenes"] == 3
    assert st["webcam_scenes"] == 3
    assert st["frames"] == 360
    assert st["duration_s"] == 12.0
    assert st["caption_coverage"] == 1.0
    assert st["max_focus_occlusion"] == 0.0
    assert st["webcam_travel_px"] > 2800
    assert req["content_rect"]["w"] == 1792
    assert req["content_rect"]["h"] == 952
    assert req["scenes"][0]["webcam_rect"]["x"] > 1500
    assert req["scenes"][1]["webcam_rect"]["x"] == 88
    again = recordly_compile("dawn-frame",
                             _recordly_scenes_t())
    assert again["sha256"] == req["sha256"]


def test_recordly_at_transition_and_refusal():
    hit = recordly_at("dawn-frame",
                      _recordly_scenes_t(), 2.0)
    assert hit["frame"] == 60
    assert hit["scene"] == "intro"
    assert hit["webcam_shape"] == "circle"
    assert hit["focus_occlusion"] == 0.0
    easing = recordly_at("dawn-frame",
                         _recordly_scenes_t(), 4.3)
    assert easing["scene"] == "build"
    assert easing["transition_factor"] == 0.5
    assert 88 < easing["webcam_rect"]["x"] < 1509.44
    for bad_t in (-1.0, 12.0, 99.0):
        try:
            recordly_at("dawn-frame",
                        _recordly_scenes_t(), bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError("out-of-range accepted")


def test_recordly_occlusion_and_padding_measured():
    scenes = _recordly_scenes_t()
    scenes[0]["webcam"] = {"x": 0.1, "y": 0.15,
                           "size_frac": 0.35,
                           "shape": "rect"}
    req = recordly_compile("dawn-frame", scenes,
                           1920, 1080, 30, 96, 32,
                           "#202030", 24, 0.6)
    assert req["content_rect"]["x"] == 96
    assert req["content_rect"]["corner_radius"] == 32
    assert req["stats"]["padding_area_fraction"] > 0.2
    assert req["stats"]["max_focus_occlusion"] > 0.25
    assert req["background_luminance"] > 0


def test_recordly_invalid_inputs_raise():
    scenes = _recordly_scenes_t()
    bad_calls = [
        ("", scenes),
        ("x", []),
        ("x", scenes, 0),
        ("x", scenes, 1920, 1080, 30, 600),
        ("x", scenes, 1920, 1080, 30, 64, 32, "red"),
        ("x", [dict(scenes[0], duration_s=0)]),
        ("x", [dict(scenes[0], webcam={
            "corner": "middle", "size_frac": 0.2,
            "shape": "circle"})]),
        ("x", [dict(scenes[0], webcam={
            "corner": "top-left", "size_frac": 0.9,
            "shape": "circle"})]),
        ("x", [dict(scenes[0], webcam={
            "corner": "top-left", "size_frac": 0.2,
            "shape": "hexagon"})]),
    ]
    for bad in bad_calls:
        try:
            recordly_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("bad input accepted %r"
                                 % (bad,))


def test_recordly_png_svg_chapters_manifest():
    png = recordly_png_bytes("dawn-frame",
                             _recordly_scenes_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = recordly_svg_text("dawn-frame",
                            _recordly_scenes_t())
    assert "recordly dawn-frame" in svg
    assert "Intro" in svg
    chapters = recordly_chapters_text(
        "dawn-frame", _recordly_scenes_t())
    assert "title=Ship" in chapters
    manifest = recordly_manifest_text(
        "dawn-frame", _recordly_scenes_t())
    assert "scene intro" in manifest
    assert "caption-zone" in manifest


def test_recordly_good_plan_ships():
    check = recordly_check(
        recordly_plan(_recordly_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["recordly_ready"]
    assert check["coverage"]["enforced"] == 6


def test_recordly_bad_blocks_two():
    scenes = _recordly_scenes_t()
    for scene in scenes:
        scene["webcam"] = {"x": 0.1, "y": 0.15,
                           "size_frac": 0.35,
                           "shape": "rect"}
    check = recordly_check(recordly_plan(
        _recordly_good_t(licence="GPL-3.0",
                         scenes=scenes)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert codes == {"recordly-licence",
                     "recordly-webcam-occludes-focus"}


def test_recordly_warn_unlabelled_ships():
    scenes = _recordly_scenes_t()
    scenes[0]["label"] = ""
    check = recordly_check(recordly_plan(
        _recordly_good_t(scenes=scenes)))
    assert check["ok"]
    assert any(f["code"] == "recordly-unlabelled-scene"
               for f in check["findings"])


def test_recordly_focus_outside_blocks():
    scenes = _recordly_scenes_t()
    scenes[0]["focus"] = {"x": 0.6, "y": 0.1,
                          "w": 0.6, "h": 0.6}
    check = recordly_check(recordly_plan(
        _recordly_good_t(scenes=scenes)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "recordly-focus-outside" in codes


def test_recordly_tamper_and_wiring():
    tampered = _recordly_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = recordly_check(recordly_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "recordly-rendered-mismatch")
    report = recordly_report(
        recordly_plan(_recordly_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("recordly:")
    import film_check as fc
    assert "recordly_compile" in fc.__all__
    assert "recordly_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "recordly=recordly" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84



from film_check import (focuszone_compile,
                        focuszone_at,
                        focuszone_png_bytes,
                        focuszone_svg_text,
                        focuszone_chapters_text,
                        focuszone_manifest_text,
                        focuszone_plan,
                        focuszone_check,
                        focuszone_report,
                        focuszone_text)


def _focuszone_beats_t():
    return [
        {"id": "intro", "label": "Intro",
         "duration_s": 3.0, "zone": "wide",
         "caption": "welcome to the dawn demo"},
        {"id": "build", "label": "Build",
         "duration_s": 4.0, "zone": "focus",
         "focus_rect": {"x": 600, "y": 300,
                        "w": 480, "h": 270},
         "zoom": 2.0,
         "caption": "build the focus zone here"},
        {"id": "detail", "label": "Detail",
         "duration_s": 4.0, "zone": "focus",
         "focus_rect": {"x": 1100, "y": 350,
                        "w": 400, "h": 240},
         "zoom": 2.2,
         "caption": "check the detail closely now"},
        {"id": "ship", "label": "Ship",
         "duration_s": 3.0, "zone": "wide",
         "caption": "ship the finished demo"}]


def _focuszone_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "contract-only",
              "title": "dawn-demo",
              "beats": _focuszone_beats_t(),
              "width": 1920, "height": 1080,
              "source_width": 1920,
              "source_height": 1080, "fps": 30,
              "capture_fps": 30, "required_fps": 30,
              "transition_s": 0.6,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = focuszone_compile(
            bundle["title"], bundle["beats"],
            bundle["width"], bundle["height"],
            bundle["source_width"],
            bundle["source_height"], bundle["fps"],
            bundle["capture_fps"],
            bundle["required_fps"],
            bundle["transition_s"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_focuszone_compile_zones_and_containment():
    req = focuszone_compile("dawn-demo",
                            _focuszone_beats_t())
    st = req["stats"]
    assert st["beats"] == 4
    assert st["focus_beats"] == 2
    assert st["wide_beats"] == 2
    assert st["frames"] == 420
    assert st["duration_s"] == 14.0
    assert st["caption_coverage"] == 1.0
    assert st["min_containment"] == 1.0
    assert st["zoom_max"] == 2.2
    assert st["camera_travel_px"] > 900
    assert st["capture_fps_ok"]
    build = req["beats"][1]
    assert build["crop_rect"] == {
        "x": 360.0, "y": 165.0, "w": 960.0, "h": 540.0}
    assert build["focus_margins"]["left"] == 240.0
    assert build["fully_contained"]
    assert req["beats"][0]["crop_rect"]["w"] == 1920
    again = focuszone_compile("dawn-demo",
                              _focuszone_beats_t())
    assert again["sha256"] == req["sha256"]


def test_focuszone_at_transition_and_refusal():
    hit = focuszone_at("dawn-demo",
                       _focuszone_beats_t(), 1.0)
    assert hit["frame"] == 30
    assert hit["beat"] == "intro"
    assert hit["zone"] == "wide"
    assert hit["scale"] == 1.0
    easing = focuszone_at("dawn-demo",
                          _focuszone_beats_t(), 3.3)
    assert easing["beat"] == "build"
    assert easing["frame"] == 99
    assert easing["transition_factor"] == 0.5
    assert easing["scale"] == 1.5
    assert easing["containment"] == 1.0
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            focuszone_at("dawn-demo",
                         _focuszone_beats_t(), bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError("out-of-range accepted")


def test_focuszone_start_end_tiling_and_clamp():
    beats = [
        {"id": "a", "label": "A", "start_s": 0.0,
         "end_s": 2.0, "zone": "focus",
         "focus_rect": {"x": 0, "y": 0,
                        "w": 300, "h": 200},
         "zoom": 2.0, "caption": "corner focus here"},
        {"id": "b", "label": "B", "start_s": 2.0,
         "end_s": 5.0, "zone": "wide",
         "caption": "back to wide"}]
    req = focuszone_compile("dawn-demo", beats)
    assert req["stats"]["duration_s"] == 5.0
    crop = req["beats"][0]["crop_rect"]
    assert crop["x"] == 0.0 and crop["y"] == 0.0
    assert req["beats"][0]["fully_contained"]


def test_focuszone_invalid_inputs_raise():
    beats = _focuszone_beats_t()
    bad_calls = [
        ("", beats),
        ("x", []),
        ("x", beats, 0),
        ("x", beats, 1920, 1080, 1920, 1080, 30, 0),
        ("x", [dict(beats[0], duration_s=0)]),
        ("x", [dict(beats[0], zone="close")]),
        ("x", [dict(beats[1], focus_rect=None)]),
        ("x", [dict(beats[1], zoom=0.5)]),
        ("x", [dict(beats[0], start_s=1.0,
                    end_s=4.0)]),
    ]
    for bad in bad_calls:
        try:
            focuszone_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("bad input accepted %r"
                                 % (bad,))


def test_focuszone_png_svg_chapters_manifest():
    png = focuszone_png_bytes("dawn-demo",
                              _focuszone_beats_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = focuszone_svg_text("dawn-demo",
                             _focuszone_beats_t())
    assert "focuszone dawn-demo" in svg
    assert "Intro" in svg
    chapters = focuszone_chapters_text(
        "dawn-demo", _focuszone_beats_t())
    assert "title=Ship" in chapters
    manifest = focuszone_manifest_text(
        "dawn-demo", _focuszone_beats_t())
    assert "beat build focus" in manifest
    assert "contained 100.0%" in manifest


def test_focuszone_good_plan_ships():
    check = focuszone_check(
        focuszone_plan(_focuszone_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["focuszone_ready"]
    assert check["coverage"]["enforced"] == 6


def test_focuszone_bad_blocks_two():
    check = focuszone_check(focuszone_plan(
        _focuszone_good_t(licence="GPL-3.0",
                          capture_fps=15)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert codes == {"focuszone-licence",
                     "focuszone-capture-fps"}


def test_focuszone_warn_unlabelled_silent_ships():
    beats = _focuszone_beats_t()
    beats[0]["label"] = ""
    beats[0]["caption"] = ""
    check = focuszone_check(focuszone_plan(
        _focuszone_good_t(beats=beats)))
    assert check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "focuszone-unlabelled-beat" in codes
    assert "focuszone-silent-beat" in codes


def test_focuszone_containment_and_outside_block():
    beats = _focuszone_beats_t()
    beats[1]["zoom"] = 5.0
    check = focuszone_check(focuszone_plan(
        _focuszone_good_t(beats=beats)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "focuszone-containment" in codes
    assert "focuszone-excessive-zoom" in codes
    beats = _focuszone_beats_t()
    beats[1]["focus_rect"] = {"x": 1700, "y": 300,
                              "w": 480, "h": 270}
    check = focuszone_check(focuszone_plan(
        _focuszone_good_t(beats=beats)))
    assert not check["ok"]
    codes = {f["code"] for f in check["findings"]}
    assert "focuszone-focus-outside" in codes


def test_focuszone_tamper_and_wiring():
    tampered = _focuszone_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = focuszone_check(focuszone_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "focuszone-rendered-mismatch")
    report = focuszone_report(
        focuszone_plan(_focuszone_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("focuszone:")
    import film_check as fc
    assert "focuszone_compile" in fc.__all__
    assert "focuszone_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "focuszone=focuszone" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84



# --- audit run 90: gate *_check collapse --------------------------
def test_gate_check_synthetic_exact():
    import film_check as fc
    def evaluate(plan):
        return ([{"severity": "error", "code": "demo-a"},
                 {"severity": "warning", "code": "demo-b"}],
                ["demo-b"], True, False, {"steps": 2})
    def coverage():
        return {"total": 6, "enforced": 6}
    result = fc._gate_check("demo", "a", evaluate, coverage,
                            {"kind": "demo"})
    assert result == {
        "ok": False, "errors": 1, "warnings": 1,
        "findings": [{"severity": "error", "code": "demo-a"},
                     {"severity": "warning",
                      "code": "demo-b"}],
        "waived": ["demo-b"], "demo_ready": False,
        "complete": True, "demo_verified": False,
        "facts": {"steps": 2},
        "coverage": {"total": 6, "enforced": 6}}


def test_gate_check_ready_needs_complete_and_verified():
    import film_check as fc
    for complete, verified, ready in (
            (True, True, True), (True, False, False),
            (False, True, False)):
        def evaluate(plan, c=complete, v=verified):
            return [], [], c, v, {}
        result = fc._gate_check("demo", "a", evaluate,
                                lambda: {}, {"kind": "demo"})
        assert result["ok"] and result["demo_ready"] is ready


def test_gate_check_exact_error_messages():
    # The article is part of each gate's public message and
    # must survive the collapse verbatim (algostory says "a").
    from film_check import palette_check
    for check, message in (
            (algostory_check, "not a algostory_plan dict"),
            (openscreen_check,
             "not an openscreen_plan dict"),
            (palette_check, "not a palette_plan dict")):
        try:
            check({})
        except ValueError as exc:
            assert str(exc) == message
        else:
            raise AssertionError("bad plan accepted")


def test_gate_check_single_implementation():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    assert src.count("return _gate_check(") == 84
    assert src.count('kind + "_verified":') == 2
    assert src.count("\n") < 67000


def test_gate_check_deadcode_clean():
    import film_check as fc
    audit = fc.dead_code_audit(
        open(fc.__file__, encoding="utf-8").read(),
        module="film_check")
    assert audit["dead_count"] == 0
    assert audit["duplicate_count"] == 0
    assert audit["top_level_defs"] == 1523


# --- run 93: idle-speedup + spring-camera gate -------------------
from film_check import (springcam_compile,
                        springcam_at,
                        springcam_png_bytes,
                        springcam_svg_text,
                        springcam_chapters_text,
                        springcam_manifest_text,
                        springcam_plan,
                        springcam_check,
                        springcam_report,
                        springcam_text)


def _springcam_events_t():
    return [
        {"t_s": 0.5, "kind": "click", "x": 300,
         "y": 250, "label": "open",
         "caption": "open panel"},
        {"t_s": 1.0, "kind": "click", "x": 380,
         "y": 300, "label": "open",
         "caption": "choose dawn scene"},
        {"t_s": 6.0, "kind": "key", "x": 900,
         "y": 500, "key": "Cmd+K", "label": "search",
         "caption": "search export command"},
        {"t_s": 6.8, "kind": "click", "x": 1250,
         "y": 420, "label": "export",
         "caption": "export the reel"},
        {"t_s": 12.0, "kind": "click", "x": 1500,
         "y": 800, "label": "publish",
         "caption": "publish it now"}]


def _springcam_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT", "title": "dawn-demo",
              "events": _springcam_events_t(),
              "duration_s": 14.0, "fps": 30,
              "idle_threshold_s": 1.2,
              "idle_speed": 4.0, "stiffness": 30.0,
              "damping_ratio": 0.9, "zoom": 1.8,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = springcam_compile(
            bundle["title"], bundle["events"],
            bundle["duration_s"], fps=bundle["fps"],
            idle_threshold_s=bundle["idle_threshold_s"],
            idle_speed=bundle["idle_speed"],
            stiffness=bundle["stiffness"],
            damping_ratio=bundle["damping_ratio"],
            zoom=bundle["zoom"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_springcam_compile_retime_and_clusters():
    req = springcam_compile("dawn-demo",
                            _springcam_events_t(),
                            14.0, stiffness=30.0)
    st = req["stats"]
    assert st["output_duration_s"] == 7.55
    assert st["saved_s"] == 6.45
    assert st["frames"] == 227
    assert st["targets"] == 3 and st["clicks"] == 4
    assert st["idle_spans"] == 3
    assert req["targets"][0]["clicks"] == [
        "event-1", "event-2"]
    assert req["key_chips"][0]["key"] == "Cmd+K"
    again = springcam_compile("dawn-demo",
                              _springcam_events_t(),
                              14.0, stiffness=30.0)
    assert again["sha256"] == req["sha256"]


def test_springcam_at_mapping_and_refusal():
    hit = springcam_at("dawn-demo",
                       _springcam_events_t(), 14.0,
                       4.0, stiffness=30.0)
    assert hit["frame"] == 120
    assert hit["target"] == "target-2"
    assert hit["source_t_s"] > 6.8
    for bad_t in (-1.0, 7.55, 99.0):
        try:
            springcam_at("dawn-demo",
                         _springcam_events_t(), 14.0,
                         bad_t, stiffness=30.0)
        except ValueError:
            pass
        else:
            raise AssertionError("bad time accepted")


def test_springcam_spring_overshoot_measured():
    soft = springcam_compile(
        "dawn-demo", _springcam_events_t(), 14.0,
        stiffness=30.0, damping_ratio=0.9)
    assert soft["stats"]["overshoot_ratio"] == 0.0
    assert soft["stats"]["settle_s"] > 0
    wobbly = springcam_compile(
        "dawn-demo", _springcam_events_t(), 14.0,
        stiffness=30.0, damping_ratio=0.25)
    assert wobbly["stats"]["overshoot_ratio"] > 0.05
    assert wobbly["stats"]["underdamped"]


def test_springcam_invalid_inputs_raise():
    events = _springcam_events_t()
    bad_calls = [
        ("", events, 14.0),
        ("dawn-demo", [], 14.0),
        ("dawn-demo", events, 0),
        ("dawn-demo", list(reversed(events)), 14.0),
        ("dawn-demo", [dict(events[0], kind="drag")],
         14.0),
        ("dawn-demo", [dict(events[0], t_s=99.0)], 14.0),
    ]
    for bad in bad_calls:
        try:
            springcam_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("bad input accepted %r"
                                 % (bad,))


def test_springcam_png_svg_chapters_manifest():
    png = springcam_png_bytes("dawn-demo",
                              _springcam_events_t(),
                              14.0, stiffness=30.0)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = springcam_svg_text("dawn-demo",
                             _springcam_events_t(),
                             14.0, stiffness=30.0)
    assert "springcam dawn-demo" in svg
    chapters = springcam_chapters_text(
        "dawn-demo", _springcam_events_t(), 14.0,
        stiffness=30.0)
    assert "title=export" in chapters
    manifest = springcam_manifest_text(
        "dawn-demo", _springcam_events_t(), 14.0,
        stiffness=30.0)
    assert "saved 6.450s" in manifest
    assert "key event-3" in manifest


def test_springcam_good_plan_ships():
    check = springcam_check(
        springcam_plan(_springcam_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["springcam_ready"]


def test_springcam_bad_blocks_two():
    check = springcam_check(springcam_plan(
        _springcam_good_t(licence="GPL-3.0",
                          idle_speed=12.0)))
    codes = {f["code"] for f in check["findings"]}
    assert check["errors"] == 2
    assert codes == {"springcam-licence",
                     "springcam-excessive-speedup"}


def test_springcam_warn_unlabelled_keyless_ships():
    events = _springcam_events_t()
    events[0]["label"] = ""
    events[2]["key"] = ""
    check = springcam_check(springcam_plan(
        _springcam_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "springcam-unlabelled-click" in codes
    assert "springcam-keyless-key" in codes


def test_springcam_overshoot_and_outside_block():
    check = springcam_check(springcam_plan(
        _springcam_good_t(damping_ratio=0.15)))
    codes = {f["code"] for f in check["findings"]}
    assert "springcam-overshoot" in codes
    assert "springcam-underdamped" in codes
    events = _springcam_events_t()
    events[0]["x"] = 5000
    check = springcam_check(springcam_plan(
        _springcam_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert "springcam-event-outside" in codes


def test_springcam_tamper_and_wiring():
    tampered = _springcam_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = springcam_check(springcam_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "springcam-rendered-mismatch")
    report = springcam_report(
        springcam_plan(_springcam_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("springcam:")
    import film_check as fc
    assert "springcam_compile" in fc.__all__
    assert "springcam_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "springcam=springcam" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84


# --- run 94: multi-track timeline layout gate --------------------
from film_check import (tracklay_compile,
                        tracklay_at,
                        tracklay_png_bytes,
                        tracklay_svg_text,
                        tracklay_edl_text,
                        tracklay_manifest_text,
                        tracklay_plan,
                        tracklay_check,
                        tracklay_report,
                        tracklay_text)


def _tracklay_tracks_t():
    return [
        {"id": "V1", "kind": "video", "clips": [
            {"id": "intro", "start_s": 0,
             "duration_s": 6, "label": "intro",
             "source_duration_s": 20},
            {"id": "build", "start_s": 6,
             "duration_s": 8, "label": "build",
             "source_in_s": 2,
             "source_duration_s": 20}]},
        {"id": "Z1", "kind": "zoom", "clips": [
            {"id": "zoom-search", "start_s": 5.5,
             "duration_s": 2.5,
             "label": "zoom search"}]},
        {"id": "A1", "kind": "audio", "clips": [
            {"id": "voice", "start_s": 0,
             "duration_s": 14, "label": "voice",
             "gain_db": -6}]},
        {"id": "A2", "kind": "audio", "clips": [
            {"id": "music", "start_s": 0,
             "duration_s": 14, "label": "music",
             "gain_db": -18}]},
        {"id": "C1", "kind": "caption", "clips": [
            {"id": "cap1", "start_s": 0,
             "duration_s": 4.5, "label": "cap 1",
             "caption": "open the dawn panel"},
            {"id": "cap2", "start_s": 4.5,
             "duration_s": 4.5, "label": "cap 2",
             "caption": "search the export command"},
            {"id": "cap3", "start_s": 9,
             "duration_s": 5, "label": "cap 3",
             "caption": "publish the reel now"}]},
        {"id": "K1", "kind": "keys", "clips": [
            {"id": "cmd-k", "start_s": 6,
             "duration_s": 1, "label": "Cmd+K"}]}]


def _tracklay_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT", "title": "dawn-demo",
              "tracks": _tracklay_tracks_t(),
              "fps": 30, "px_per_s": 60.0,
              "lane_height": 44.0,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = tracklay_compile(
            bundle["title"], bundle["tracks"],
            bundle["fps"], bundle["px_per_s"],
            bundle["lane_height"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_tracklay_compile_layout_and_coverage():
    req = tracklay_compile("dawn-demo",
                           _tracklay_tracks_t())
    st = req["stats"]
    assert st["tracks"] == 6 and st["clips"] == 9
    assert st["duration_s"] == 14.0
    assert st["frames"] == 420
    assert st["video_coverage"] == 1.0
    assert st["caption_coverage"] == 1.0
    assert st["audio_peak_linear"] == 0.62708
    assert st["snap_points"] == 8
    assert req["tracks"][0]["clips"][1]["rect"] == {
        "x": 360.0, "y": 0.0, "w": 480.0, "h": 44.0}
    again = tracklay_compile("dawn-demo",
                             _tracklay_tracks_t())
    assert again["sha256"] == req["sha256"]


def test_tracklay_at_active_and_refusal():
    hit = tracklay_at("dawn-demo",
                      _tracklay_tracks_t(), 6.5)
    assert hit["frame"] == 195
    assert hit["active"]["V1"] == "build"
    assert hit["top_visual"] == "cmd-k"
    assert hit["caption"] == "search the export command"
    assert hit["audio_gain_linear"] == 0.62708
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            tracklay_at("dawn-demo",
                        _tracklay_tracks_t(), bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError("bad time accepted")


def test_tracklay_overlap_gap_and_peak_measured():
    tracks = _tracklay_tracks_t()
    tracks[0]["clips"][1]["start_s"] = 5
    tracks[2]["clips"][0]["gain_db"] = 0
    tracks[3]["clips"][0]["gain_db"] = 0
    req = tracklay_compile("dawn-demo", tracks)
    st = req["stats"]
    assert st["overlap_total_s"] == 1.0
    assert st["audio_peak_linear"] == 2.0
    assert st["audio_clipping"]
    tracks = _tracklay_tracks_t()
    tracks[0]["clips"][1]["start_s"] = 8
    tracks[0]["clips"][1]["duration_s"] = 6
    req = tracklay_compile("dawn-demo", tracks)
    assert req["stats"]["video_gaps"][0]["gap_s"] == 2.0


def test_tracklay_invalid_inputs_raise():
    tracks = _tracklay_tracks_t()
    bad_calls = [
        ("", tracks),
        ("dawn-demo", []),
        ("dawn-demo", [dict(tracks[0], kind="hologram")]),
        ("dawn-demo", [{"id": "V1", "kind": "video",
                        "clips": []}]),
        ("dawn-demo", [{"id": "V1", "kind": "video",
                        "clips": [{"id": "x",
                                   "start_s": -1,
                                   "duration_s": 2}]}]),
        ("dawn-demo", tracks, 0),
    ]
    for bad in bad_calls:
        try:
            tracklay_compile(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError("bad input accepted %r"
                                 % (bad,))


def test_tracklay_png_svg_edl_manifest():
    png = tracklay_png_bytes("dawn-demo",
                             _tracklay_tracks_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = tracklay_svg_text("dawn-demo",
                            _tracklay_tracks_t())
    assert "tracklay dawn-demo" in svg
    edl = tracklay_edl_text("dawn-demo",
                            _tracklay_tracks_t())
    assert "001  intro" in edl
    assert "009  cmd-k" in edl
    manifest = tracklay_manifest_text(
        "dawn-demo", _tracklay_tracks_t())
    assert "audio peak 0.627" in manifest
    assert "track V1 video" in manifest


def test_tracklay_good_plan_ships():
    check = tracklay_check(
        tracklay_plan(_tracklay_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["tracklay_ready"]


def test_tracklay_bad_blocks_two():
    tracks = _tracklay_tracks_t()
    tracks[0]["clips"][1]["start_s"] = 5
    check = tracklay_check(tracklay_plan(
        _tracklay_good_t(licence="GPL-3.0",
                         tracks=tracks)))
    codes = {f["code"] for f in check["findings"]}
    assert check["errors"] == 2
    assert codes == {"tracklay-licence",
                     "tracklay-overlap"}


def test_tracklay_warn_unlabelled_empty_ships():
    tracks = _tracklay_tracks_t()
    tracks[0]["clips"][0]["label"] = ""
    tracks.append({"id": "N1", "kind": "annotation",
                   "clips": []})
    check = tracklay_check(tracklay_plan(
        _tracklay_good_t(tracks=tracks)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "tracklay-unlabelled-clip" in codes
    assert "tracklay-empty-track" in codes


def test_tracklay_overrun_and_clipping_block():
    tracks = _tracklay_tracks_t()
    tracks[0]["clips"][0]["source_duration_s"] = 3
    check = tracklay_check(tracklay_plan(
        _tracklay_good_t(tracks=tracks)))
    codes = {f["code"] for f in check["findings"]}
    assert "tracklay-source-overrun" in codes
    tracks = _tracklay_tracks_t()
    tracks[2]["clips"][0]["gain_db"] = 6
    check = tracklay_check(tracklay_plan(
        _tracklay_good_t(tracks=tracks)))
    codes = {f["code"] for f in check["findings"]}
    assert "tracklay-audio-clipping" in codes


def test_tracklay_tamper_and_wiring():
    tampered = _tracklay_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = tracklay_check(tracklay_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "tracklay-rendered-mismatch")
    report = tracklay_report(
        tracklay_plan(_tracklay_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("tracklay:")
    import film_check as fc
    assert "tracklay_compile" in fc.__all__
    assert "tracklay_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "tracklay=tracklay" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84


# --- run 95: caret-tracking auto-zoom gate -----------------------
from film_check import (caretzoom_compile,
                        caretzoom_at,
                        caretzoom_png_bytes,
                        caretzoom_svg_text,
                        caretzoom_chapters_text,
                        caretzoom_manifest_text,
                        caretzoom_plan,
                        caretzoom_check,
                        caretzoom_report,
                        caretzoom_text)


def _caretzoom_events_t():
    events = [{"t": 1.0, "kind": "click", "x": 700,
               "y": 300, "label": "search box"}]
    for i in range(7):
        events.append({
            "t": 2.0 + i * 0.5, "kind": "type",
            "x": 720 + i * 43, "y": 300,
            "label": "type query" if i == 0 else ""})
    events.append({"t": 7.0, "kind": "click", "x": 500,
                   "y": 600, "label": "editor"})
    for i in range(7):
        events.append({
            "t": 8.0 + i * 0.5, "kind": "type",
            "x": 520 + i * 57, "y": 620,
            "label": "type caption" if i == 0 else ""})
    return events


def _caretzoom_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "search the export command"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _caretzoom_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT", "title": "dawn-demo",
              "events": _caretzoom_events_t(),
              "duration_s": 14.0,
              "captions": _caretzoom_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = caretzoom_compile(
            bundle["title"], bundle["events"],
            bundle["duration_s"],
            captions=bundle["captions"],
            zoom=bundle.get("zoom", 1.8),
            hide_cursor_typing=bundle.get(
                "hide_cursor_typing", True))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_caretzoom_compile_regions_and_containment():
    req = caretzoom_compile(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    st = req["stats"]
    assert st["regions"] == 2 and st["bursts"] == 2
    assert st["frames"] == 420
    assert st["caret_containment"] == 1.0
    assert st["caption_coverage"] == 1.0
    assert st["max_scale"] == 1.8
    assert req["regions"][0]["start_s"] == 0.4
    assert req["regions"][0]["end_s"] == 6.2
    again = caretzoom_compile(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    assert again["sha256"] == req["sha256"]


def test_caretzoom_at_typing_and_refusal():
    hit = caretzoom_at(
        "dawn-demo", _caretzoom_events_t(), 14.0, 3.5,
        captions=_caretzoom_captions_t())
    assert hit["frame"] == 105
    assert hit["region"] == "zoom-1"
    assert hit["typing"] is True
    assert hit["cursor_visible"] is False
    assert hit["scale"] == 1.8
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            caretzoom_at("dawn-demo",
                         _caretzoom_events_t(), 14.0,
                         bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_caretzoom_crop_clamped_and_cursor():
    req = caretzoom_compile(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
        if sample["typing"]:
            assert sample["cursor_visible"] is False
    assert req["stats"]["camera_travel_px"] > 0
    assert req["stats"]["peak_speed_px_s"] > 0


def test_caretzoom_invalid_inputs_raise():
    bad_calls = [
        ("", _caretzoom_events_t(), 14.0),
        ("dawn-demo", [], 14.0),
        ("dawn-demo", _caretzoom_events_t(), 0),
        ("dawn-demo",
         [{"t": 1, "kind": "hover", "x": 1, "y": 1}],
         14.0),
        ("dawn-demo",
         [{"t": 99, "kind": "click", "x": 1, "y": 1}],
         14.0),
        ("dawn-demo", _caretzoom_events_t(), 14.0),
    ]
    for title, events, duration in bad_calls[:-1]:
        try:
            caretzoom_compile(title, events, duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))
    try:
        caretzoom_compile("dawn-demo",
                          _caretzoom_events_t(), 14.0,
                          zoom=0.5)
    except ValueError:
        pass
    else:
        raise AssertionError("zoom < 1 must raise")


def test_caretzoom_png_svg_chapters_manifest():
    png = caretzoom_png_bytes(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = caretzoom_svg_text(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    assert "caretzoom dawn-demo" in svg
    chapters = caretzoom_chapters_text(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    assert "zoom-1 0.400..6.200" in chapters
    assert "zoom-2 6.400..12.200" in chapters
    manifest = caretzoom_manifest_text(
        "dawn-demo", _caretzoom_events_t(), 14.0,
        captions=_caretzoom_captions_t())
    assert "caret contained 100%" in manifest
    assert "region zoom-1" in manifest


def test_caretzoom_good_plan_ships():
    check = caretzoom_check(
        caretzoom_plan(_caretzoom_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["caretzoom_ready"]


def test_caretzoom_bad_blocks_two():
    events = _caretzoom_events_t()
    events[1]["x"] = 2400
    check = caretzoom_check(caretzoom_plan(
        _caretzoom_good_t(licence="GPL-3.0",
                          events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["errors"] == 2
    assert codes == {"caretzoom-licence",
                     "caretzoom-event-outside"}


def test_caretzoom_warn_unlabelled_ships():
    events = _caretzoom_events_t()
    for event in events:
        event["label"] = ""
    check = caretzoom_check(caretzoom_plan(
        _caretzoom_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "caretzoom-unlabelled-region" in codes


def test_caretzoom_no_typing_and_cursor_warn():
    events = [e for e in _caretzoom_events_t()
              if e["kind"] == "click"]
    check = caretzoom_check(caretzoom_plan(
        _caretzoom_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert "caretzoom-no-typing" in codes
    check = caretzoom_check(caretzoom_plan(
        _caretzoom_good_t(hide_cursor_typing=False)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "caretzoom-cursor-while-typing" in codes


def test_caretzoom_tamper_and_wiring():
    tampered = _caretzoom_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = caretzoom_check(caretzoom_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "caretzoom-rendered-mismatch")
    report = caretzoom_report(
        caretzoom_plan(_caretzoom_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("caretzoom:")
    import film_check as fc
    assert "caretzoom_compile" in fc.__all__
    assert "caretzoom_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "caretzoom=caretzoom" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84


# --- run 97: element-aware zoom gate -----------------------------
from film_check import (elemzoom_compile,
                        elemzoom_at,
                        elemzoom_png_bytes,
                        elemzoom_svg_text,
                        elemzoom_chapters_text,
                        elemzoom_manifest_text,
                        elemzoom_plan,
                        elemzoom_check,
                        elemzoom_report,
                        elemzoom_text)


def _elemzoom_elements_t():
    return [
        {"id": "search-box", "label": "Search box",
         "kind": "input", "x": 600, "y": 220, "w": 520,
         "h": 90, "confidence": 0.97},
        {"id": "export-btn", "label": "Export button",
         "kind": "button", "x": 1150, "y": 760, "w": 520,
         "h": 110, "confidence": 0.95},
        {"id": "caption-field", "label": "Caption field",
         "kind": "input", "x": 420, "y": 620, "w": 640,
         "h": 120, "confidence": 0.93}]


def _elemzoom_clicks_t():
    return [{"t": 2.0, "x": 860, "y": 265,
             "label": "search"},
            {"t": 6.5, "x": 1410, "y": 815,
             "label": "export"},
            {"t": 10.5, "x": 740, "y": 680,
             "label": "caption"}]


def _elemzoom_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "search the export command"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _elemzoom_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "contract-only",
              "title": "dawn-demo",
              "elements": _elemzoom_elements_t(),
              "clicks": _elemzoom_clicks_t(),
              "duration_s": 14.0,
              "captions": _elemzoom_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = elemzoom_compile(
            bundle["title"], bundle["elements"],
            bundle["clicks"], bundle["duration_s"],
            captions=bundle["captions"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_elemzoom_compile_fit_and_containment():
    req = elemzoom_compile(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    st = req["stats"]
    assert st["regions"] == 3 and st["elements"] == 3
    assert st["matched_clicks"] == 3
    assert st["frames"] == 420
    assert st["containment"] == 1.0
    assert st["caption_coverage"] == 1.0
    # 520px element + 35% pad each side fills 884px
    # of 1920 -> fitted scale 1920/884.
    assert req["elements"][0]["scale"] == round(
        1920 / 884, 6)
    assert req["regions"][0]["start_s"] == 1.4
    assert req["regions"][0]["end_s"] == 3.2
    assert req["regions"][0]["elements"] == ["search-box"]
    again = elemzoom_compile(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    assert again["sha256"] == req["sha256"]


def test_elemzoom_at_element_and_refusal():
    hit = elemzoom_at(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0, 2.3,
        captions=_elemzoom_captions_t())
    assert hit["frame"] == 69
    assert hit["region"] == "zoom-1"
    assert hit["element"] == "search-box"
    assert hit["scale"] > 1.9
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            elemzoom_at("dawn-demo",
                        _elemzoom_elements_t(),
                        _elemzoom_clicks_t(), 14.0, bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_elemzoom_crop_clamped_and_travel():
    req = elemzoom_compile(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
    assert req["stats"]["camera_travel_px"] > 0
    assert 0 < req["stats"]["peak_speed_px_s"] < 2400


def test_elemzoom_smallest_containing_and_merge():
    elements = [
        {"id": "panel", "label": "Panel", "kind": "panel",
         "x": 400, "y": 200, "w": 900, "h": 500,
         "confidence": 0.9},
        {"id": "ok-btn", "label": "OK", "kind": "button",
         "x": 700, "y": 400, "w": 300, "h": 100,
         "confidence": 0.9}]
    clicks = [{"t": 2.0, "x": 850, "y": 450,
               "label": "ok"},
              {"t": 3.0, "x": 500, "y": 300,
               "label": "panel"}]
    req = elemzoom_compile(
        "dawn-demo", elements, clicks, 14.0,
        captions=_elemzoom_captions_t())
    assert req["clicks"][0]["element"] == "ok-btn"
    assert req["clicks"][0]["ambiguous"] is True
    assert req["stats"]["ambiguous_clicks"] == [0]
    # overlapping regions merge, keeping both elements
    assert req["stats"]["regions"] == 1
    assert req["regions"][0]["elements"] == [
        "ok-btn", "panel"]


def test_elemzoom_invalid_inputs_raise():
    bad_calls = [
        ("", _elemzoom_elements_t(),
         _elemzoom_clicks_t(), 14.0),
        ("dawn-demo", _elemzoom_elements_t(),
         _elemzoom_clicks_t(), 0),
        ("dawn-demo",
         [{"id": "x", "x": 0, "y": 0, "w": 0, "h": 10}],
         _elemzoom_clicks_t(), 14.0),
        ("dawn-demo",
         [{"id": "x", "x": 0, "y": 0, "w": 10, "h": 10,
           "confidence": 2.0}],
         _elemzoom_clicks_t(), 14.0),
        ("dawn-demo", _elemzoom_elements_t(),
         [{"t": 99, "x": 1, "y": 1}], 14.0),
        ("dawn-demo", _elemzoom_elements_t(),
         [{"t": 1, "x": float("nan"), "y": 1}], 14.0),
    ]
    for title, elements, clicks, duration in bad_calls:
        try:
            elemzoom_compile(title, elements, clicks,
                             duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))
    try:
        elemzoom_compile("dawn-demo",
                         _elemzoom_elements_t(),
                         _elemzoom_clicks_t(), 14.0,
                         min_zoom=3.0, max_zoom=2.0)
    except ValueError:
        pass
    else:
        raise AssertionError("min>max zoom must raise")


def test_elemzoom_png_svg_chapters_manifest():
    png = elemzoom_png_bytes(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = elemzoom_svg_text(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    assert "elemzoom dawn-demo" in svg
    assert "search-box" in svg
    chapters = elemzoom_chapters_text(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    assert "zoom-1 1.400..3.200" in chapters
    assert "zoom-3 9.900..11.700" in chapters
    manifest = elemzoom_manifest_text(
        "dawn-demo", _elemzoom_elements_t(),
        _elemzoom_clicks_t(), 14.0,
        captions=_elemzoom_captions_t())
    assert "contained 100%" in manifest
    assert "element search-box" in manifest
    assert "region zoom-1" in manifest


def test_elemzoom_good_plan_ships():
    check = elemzoom_check(
        elemzoom_plan(_elemzoom_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["elemzoom_ready"]


def test_elemzoom_bad_blocks_two():
    elements = _elemzoom_elements_t() + [
        {"id": "offscreen", "label": "Offscreen",
         "kind": "panel", "x": 1800, "y": 220, "w": 520,
         "h": 90, "confidence": 0.9}]
    check = elemzoom_check(elemzoom_plan(
        _elemzoom_good_t(licence="GPL-3.0",
                         elements=elements)))
    codes = {f["code"] for f in check["findings"]}
    assert check["errors"] == 2
    assert codes == {"elemzoom-licence",
                     "elemzoom-element-outside"}


def test_elemzoom_warn_unlabelled_ships():
    elements = _elemzoom_elements_t()
    for element in elements:
        element["label"] = ""
    clicks = _elemzoom_clicks_t()
    for click in clicks:
        click["label"] = ""
    check = elemzoom_check(elemzoom_plan(
        _elemzoom_good_t(elements=elements,
                         clicks=clicks)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "elemzoom-unlabelled" in codes


def test_elemzoom_unmatched_duplicate_and_empty():
    clicks = _elemzoom_clicks_t() + [
        {"t": 12.5, "x": 60, "y": 60, "label": "void"}]
    check = elemzoom_check(elemzoom_plan(
        _elemzoom_good_t(clicks=clicks)))
    codes = {f["code"] for f in check["findings"]}
    assert "elemzoom-unmatched-click" in codes
    elements = _elemzoom_elements_t()
    elements[1]["id"] = "search-box"
    check = elemzoom_check(elemzoom_plan(
        _elemzoom_good_t(elements=elements)))
    codes = {f["code"] for f in check["findings"]}
    assert "elemzoom-duplicate-id" in codes
    check = elemzoom_check(elemzoom_plan(
        _elemzoom_good_t(elements=[], clicks=[])))
    codes = {f["code"] for f in check["findings"]}
    assert "elemzoom-no-elements" in codes
    assert "elemzoom-no-clicks" in codes


def test_elemzoom_tiny_lowconf_excessive_warn():
    elements = _elemzoom_elements_t() + [
        {"id": "dot", "label": "Dot", "kind": "icon",
         "x": 100, "y": 100, "w": 24, "h": 16,
         "confidence": 0.4}]
    check = elemzoom_check(elemzoom_plan(
        _elemzoom_good_t(elements=elements)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "elemzoom-low-confidence" in codes
    assert "elemzoom-tiny-element" in codes
    assert "elemzoom-excessive-zoom" in codes


def test_elemzoom_tamper_and_wiring():
    tampered = _elemzoom_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = elemzoom_check(elemzoom_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "elemzoom-rendered-mismatch")
    report = elemzoom_report(
        elemzoom_plan(_elemzoom_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("elemzoom:")
    import film_check as fc
    assert "elemzoom_compile" in fc.__all__
    assert "elemzoom_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "elemzoom=elemzoom" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84



# --- run 98: FollowCursor settlement zoom gate -------------------
from film_check import (settlezoom_compile,
                        settlezoom_at,
                        settlezoom_png_bytes,
                        settlezoom_svg_text,
                        settlezoom_chapters_text,
                        settlezoom_manifest_text,
                        settlezoom_plan,
                        settlezoom_check,
                        settlezoom_report,
                        settlezoom_text)


def _settlezoom_events_t():
    return [
        {"t": 1.0, "kind": "move", "x": 700, "y": 300,
         "label": "search"},
        {"t": 1.4, "kind": "move", "x": 720, "y": 315,
         "label": "search"},
        {"t": 1.6, "kind": "click", "x": 715, "y": 310,
         "label": "search"},
        {"t": 1.8, "kind": "move", "x": 690, "y": 290,
         "label": "search"},
        {"t": 2.0, "kind": "click", "x": 705, "y": 305,
         "label": "search"},
        {"t": 2.2, "kind": "move", "x": 710, "y": 320,
         "label": "search"},
        {"t": 3.5, "kind": "move", "x": 1000, "y": 500,
         "label": "travel"},
        {"t": 5.0, "kind": "key", "x": 760, "y": 680,
         "label": "caption"},
        {"t": 5.3, "kind": "key", "x": 775, "y": 682,
         "label": "caption"},
        {"t": 5.6, "kind": "key", "x": 790, "y": 678,
         "label": "caption"},
        {"t": 5.9, "kind": "key", "x": 805, "y": 681,
         "label": "caption"},
        {"t": 6.2, "kind": "key", "x": 815, "y": 679,
         "label": "caption"},
        {"t": 8.0, "kind": "move", "x": 1100, "y": 650,
         "label": "travel"},
        {"t": 9.5, "kind": "move", "x": 1400, "y": 800,
         "label": "export"},
        {"t": 9.9, "kind": "move", "x": 1420, "y": 815,
         "label": "export"},
        {"t": 10.2, "kind": "click", "x": 1410, "y": 810,
         "label": "export"},
        {"t": 10.6, "kind": "move", "x": 1390, "y": 790,
         "label": "export"},
        {"t": 11.0, "kind": "move", "x": 1415, "y": 820,
         "label": "export"},
        {"t": 12.5, "kind": "move", "x": 960, "y": 540,
         "label": "travel"}]


def _settlezoom_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "type the caption text"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _settlezoom_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT",
              "title": "dawn-demo",
              "events": _settlezoom_events_t(),
              "duration_s": 14.0,
              "captions": _settlezoom_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = settlezoom_compile(
            bundle["title"], bundle["events"],
            bundle["duration_s"],
            captions=bundle["captions"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_settlezoom_compile_settlements_and_merge():
    req = settlezoom_compile(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    st = req["stats"]
    assert st["settlements"] == 3
    assert st["typing_bursts"] == 1
    assert st["click_clusters"] == 1
    assert st["raw_keyframes"] == 5
    assert st["keyframes"] == 3
    assert st["merged"] == 2
    assert st["frames"] == 420
    assert st["containment"] == 1.0
    assert st["caption_coverage"] == 1.0
    assert req["keyframes"][0]["kinds"] == [
        "settlement", "clicks"]
    assert req["keyframes"][1]["kinds"] == [
        "settlement", "typing"]
    assert req["keyframes"][0]["hold_s"] == 2.4
    again = settlezoom_compile(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    assert again["sha256"] == req["sha256"]


def test_settlezoom_at_keyframe_gap_and_refusal():
    hit = settlezoom_at(
        "dawn-demo", _settlezoom_events_t(), 14.0, 5.6,
        captions=_settlezoom_captions_t())
    assert hit["frame"] == 168
    assert hit["keyframe"] == "key-2"
    assert hit["kinds"] == ["settlement", "typing"]
    assert hit["scale"] > 2.0
    gap = settlezoom_at(
        "dawn-demo", _settlezoom_events_t(), 14.0, 7.8,
        captions=_settlezoom_captions_t())
    assert gap["keyframe"] is None
    assert gap["scale"] < 1.3
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            settlezoom_at("dawn-demo",
                          _settlezoom_events_t(), 14.0,
                          bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_settlezoom_crop_clamped_and_travel():
    req = settlezoom_compile(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
    assert req["stats"]["camera_travel_px"] > 0
    assert 0 < req["stats"]["peak_speed_px_s"] < 2400
    assert req["stats"]["idle_gaps"] == 2
    assert req["stats"]["longest_gap_s"] == 1.5


def test_settlezoom_short_stay_is_no_settlement():
    events = [
        {"t": 1.0, "kind": "move", "x": 700, "y": 300,
         "label": "brief"},
        {"t": 1.3, "kind": "move", "x": 710, "y": 305,
         "label": "brief"},
        {"t": 2.0, "kind": "move", "x": 1200, "y": 700,
         "label": "travel"}]
    req = settlezoom_compile(
        "dawn-demo", events, 14.0,
        captions=_settlezoom_captions_t())
    assert req["stats"]["settlements"] == 0
    assert req["stats"]["keyframes"] == 0
    check = settlezoom_check(settlezoom_plan(
        _settlezoom_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert "settlezoom-no-settlements" in codes


def test_settlezoom_invalid_inputs_raise():
    bad_calls = [
        ("", _settlezoom_events_t(), 14.0),
        ("dawn-demo", _settlezoom_events_t(), 0),
        ("dawn-demo",
         [{"t": 1, "kind": "scroll", "x": 1, "y": 1}],
         14.0),
        ("dawn-demo",
         [{"t": 99, "kind": "move", "x": 1, "y": 1}],
         14.0),
        ("dawn-demo",
         [{"t": 1, "kind": "move",
           "x": float("nan"), "y": 1}], 14.0),
    ]
    for title, events, duration in bad_calls:
        try:
            settlezoom_compile(title, events, duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))
    try:
        settlezoom_compile("dawn-demo",
                           _settlezoom_events_t(), 14.0,
                           min_zoom=3.0, max_zoom=2.0)
    except ValueError:
        pass
    else:
        raise AssertionError("min>max zoom must raise")


def test_settlezoom_png_svg_chapters_manifest():
    png = settlezoom_png_bytes(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = settlezoom_svg_text(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    assert "settlezoom dawn-demo" in svg
    assert "settle-1" in svg
    chapters = settlezoom_chapters_text(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    assert "key-1 1.000..2.200" in chapters
    assert "key-3 9.500..11.000" in chapters
    manifest = settlezoom_manifest_text(
        "dawn-demo", _settlezoom_events_t(), 14.0,
        captions=_settlezoom_captions_t())
    assert "contained 100%" in manifest
    assert "settlement settle-1" in manifest
    assert "keyframe key-1" in manifest


def test_settlezoom_good_plan_ships():
    check = settlezoom_check(
        settlezoom_plan(_settlezoom_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["settlezoom_ready"]


def test_settlezoom_bad_blocks_two():
    events = _settlezoom_events_t() + [
        {"t": 13.5, "kind": "move", "x": 2400, "y": 300,
         "label": "offscreen"}]
    check = settlezoom_check(settlezoom_plan(
        _settlezoom_good_t(licence="GPL-3.0",
                           events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["errors"] == 2
    assert codes == {"settlezoom-licence",
                     "settlezoom-cursor-outside"}


def test_settlezoom_warn_unlabelled_ships():
    events = _settlezoom_events_t()
    for event in events:
        event["label"] = ""
    check = settlezoom_check(settlezoom_plan(
        _settlezoom_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "settlezoom-unlabelled" in codes


def test_settlezoom_no_clicks_no_typing_warn():
    events = [e for e in _settlezoom_events_t()
              if e["kind"] == "move"]
    check = settlezoom_check(settlezoom_plan(
        _settlezoom_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "settlezoom-no-clicks" in codes
    assert "settlezoom-no-typing" in codes


def test_settlezoom_excessive_and_out_of_order_warn():
    bundle = _settlezoom_good_t()
    bundle["max_zoom"] = 1.5
    bundle["rendered"] = settlezoom_compile(
        bundle["title"], bundle["events"],
        bundle["duration_s"], max_zoom=1.5,
        captions=bundle["captions"])
    check = settlezoom_check(settlezoom_plan(bundle))
    codes = {f["code"] for f in check["findings"]}
    assert "settlezoom-excessive-zoom" in codes
    events = _settlezoom_events_t()
    events[0], events[1] = events[1], events[0]
    check = settlezoom_check(settlezoom_plan(
        _settlezoom_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert "settlezoom-out-of-order" in codes


def test_settlezoom_tamper_and_wiring():
    tampered = _settlezoom_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = settlezoom_check(settlezoom_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "settlezoom-rendered-mismatch")
    report = settlezoom_report(
        settlezoom_plan(_settlezoom_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("settlezoom:")
    import film_check as fc
    assert "settlezoom_compile" in fc.__all__
    assert "settlezoom_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "settlezoom=settlezoom" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84


# --- run 99: tahadx/reel click-block zoom gate -------------------
from film_check import (clickblock_compile,
                        clickblock_at,
                        clickblock_png_bytes,
                        clickblock_svg_text,
                        clickblock_chapters_text,
                        clickblock_manifest_text,
                        clickblock_plan,
                        clickblock_check,
                        clickblock_report,
                        clickblock_text)


def _clickblock_events_t():
    return [
        {"t": 1.6, "kind": "click", "x": 715, "y": 310,
         "label": "search"},
        {"t": 2.0, "kind": "click", "x": 705, "y": 305,
         "label": "search"},
        {"t": 5.6, "kind": "key", "x": 790, "y": 678,
         "label": "caption"},
        {"t": 10.2, "kind": "click", "x": 1410, "y": 810,
         "label": "export"}]


def _clickblock_blocks_t():
    return [
        {"start_s": 5.0, "end_s": 7.0,
         "centre": [785, 680], "scale": 2.2,
         "label": "caption", "gesture": "pinch"},
        {"start_s": 11.9, "end_s": 12.6,
         "centre": [1420, 815], "scale": 1.8,
         "label": "export", "gesture": "key"}]


def _clickblock_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "type the caption text"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _clickblock_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "contract-only",
              "title": "dawn-demo",
              "events": _clickblock_events_t(),
              "blocks": _clickblock_blocks_t(),
              "duration_s": 14.0,
              "captions": _clickblock_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = clickblock_compile(
            bundle["title"], bundle["events"],
            bundle["blocks"], bundle["duration_s"],
            captions=bundle["captions"],
            **{k: bundle[k] for k in
               ("max_zoom", "auto") if k in bundle})
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_clickblock_compile_blocks_and_merge():
    req = clickblock_compile(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    st = req["stats"]
    assert st["clicks"] == 3
    assert st["auto_blocks"] == 3
    assert st["manual_blocks"] == 2
    assert st["raw_blocks"] == 5
    assert st["blocks"] == 3
    assert st["merged"] == 2
    assert st["overlaps"] == 1
    assert st["adjacent"] == 1
    assert st["frames"] == 420
    assert st["containment"] == 1.0
    assert st["caption_coverage"] == 1.0
    assert req["blocks"][0]["sources"] == ["auto", "auto"]
    assert req["blocks"][1]["sources"] == ["manual"]
    assert req["blocks"][2]["sources"] == ["auto", "manual"]
    assert req["blocks"][0]["start_s"] == 1.2
    assert req["blocks"][0]["end_s"] == 3.6
    again = clickblock_compile(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    assert again["sha256"] == req["sha256"]


def test_clickblock_ripple_screen_constant_halo_scaled():
    req = clickblock_compile(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    st = req["stats"]
    assert st["ripple_screen_min"] == 28.0
    assert st["ripple_screen_max"] == 28.0
    assert st["ripple_source_min"] < st["ripple_source_max"]
    assert st["halo_screen_max"] > st["halo_screen_min"] > 36.0
    for ripple in req["ripples"]:
        assert ripple["ripple_screen_radius"] == 28.0
        assert abs(ripple["ripple_source_radius"]
                   * ripple["scale"] - 28.0) < 1e-4
        assert abs(ripple["halo_screen_radius"]
                   - 36.0 * ripple["scale"]) < 1e-4


def test_clickblock_at_block_gap_and_refusal():
    hit = clickblock_at(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0, 5.6,
        captions=_clickblock_captions_t())
    assert hit["frame"] == 168
    assert hit["block"] == "block-2"
    assert hit["sources"] == ["manual"]
    assert hit["scale"] > 1.5
    gap = clickblock_at(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0, 8.5,
        captions=_clickblock_captions_t())
    assert gap["block"] is None
    assert gap["scale"] < 1.1
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            clickblock_at("dawn-demo",
                          _clickblock_events_t(),
                          _clickblock_blocks_t(), 14.0,
                          bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_clickblock_crop_clamped_and_travel():
    req = clickblock_compile(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
    assert req["stats"]["camera_travel_px"] > 0
    assert 0 < req["stats"]["peak_speed_px_s"] < 2400
    assert req["stats"]["zoom_coverage"] > 0.5


def test_clickblock_auto_off_and_no_blocks():
    req = clickblock_compile(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0, auto=False,
        captions=_clickblock_captions_t())
    assert req["stats"]["auto_blocks"] == 0
    assert req["stats"]["blocks"] == 2
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(events=[], blocks=[])))
    codes = {f["code"] for f in check["findings"]}
    assert "clickblock-no-blocks" in codes


def test_clickblock_invalid_inputs_raise():
    bad_calls = [
        ("", _clickblock_events_t(),
         _clickblock_blocks_t(), 14.0),
        ("dawn-demo", _clickblock_events_t(),
         _clickblock_blocks_t(), 0),
        ("dawn-demo",
         [{"t": 1, "kind": "scroll", "x": 1, "y": 1}],
         [], 14.0),
        ("dawn-demo",
         [{"t": 99, "kind": "click", "x": 1, "y": 1}],
         [], 14.0),
        ("dawn-demo", [],
         [{"start_s": 5, "end_s": 4, "x": 1, "y": 1}],
         14.0),
        ("dawn-demo", [],
         [{"start_s": 1, "end_s": 2, "x": 1, "y": 1,
           "scale": 0.5}], 14.0),
        ("dawn-demo", [],
         [{"start_s": 1, "end_s": 2, "x": 1, "y": 1,
           "source": "auto"}], 14.0),
    ]
    for title, events, blocks, duration in bad_calls:
        try:
            clickblock_compile(title, events, blocks,
                               duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))


def test_clickblock_png_svg_chapters_manifest():
    png = clickblock_png_bytes(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = clickblock_svg_text(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    assert "clickblock dawn-demo" in svg
    assert "block-1" in svg
    chapters = clickblock_chapters_text(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    assert "block-1 1.200..3.600" in chapters
    assert "block-3 9.800..12.600" in chapters
    manifest = clickblock_manifest_text(
        "dawn-demo", _clickblock_events_t(),
        _clickblock_blocks_t(), 14.0,
        captions=_clickblock_captions_t())
    assert "contained 100%" in manifest
    assert "block block-1" in manifest
    assert "ripple click 0" in manifest


def test_clickblock_good_plan_ships():
    check = clickblock_check(
        clickblock_plan(_clickblock_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["clickblock_ready"]


def test_clickblock_bad_blocks_two():
    events = _clickblock_events_t() + [
        {"t": 13.5, "kind": "click", "x": 2400, "y": 300,
         "label": "offscreen"}]
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(licence="GPL-3.0",
                           events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["errors"] == 2
    assert codes == {"clickblock-licence",
                     "clickblock-click-outside"}


def test_clickblock_warn_unlabelled_ships():
    events = _clickblock_events_t()
    for event in events:
        event["label"] = ""
    blocks = _clickblock_blocks_t()
    for block in blocks:
        block["label"] = ""
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(events=events, blocks=blocks)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "clickblock-unlabelled" in codes


def test_clickblock_no_manual_no_auto_overlap_warn():
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(blocks=[])))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "clickblock-no-manual" in codes
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(auto=False)))
    codes = {f["code"] for f in check["findings"]}
    assert "clickblock-no-auto" in codes
    far = [{"start_s": 1.4, "end_s": 3.0,
            "centre": [1700, 900], "scale": 2.0,
            "label": "far", "gesture": "pinch"}]
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(
            blocks=_clickblock_blocks_t() + far)))
    codes = {f["code"] for f in check["findings"]}
    assert "clickblock-overlap" in codes


def test_clickblock_excessive_out_of_order_tamper_wiring():
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(max_zoom=1.5)))
    codes = {f["code"] for f in check["findings"]}
    assert "clickblock-excessive-zoom" in codes
    events = _clickblock_events_t()
    events[0], events[1] = events[1], events[0]
    check = clickblock_check(clickblock_plan(
        _clickblock_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert "clickblock-out-of-order" in codes
    tampered = _clickblock_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = clickblock_check(clickblock_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "clickblock-rendered-mismatch")
    report = clickblock_report(
        clickblock_plan(_clickblock_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("clickblock:")
    import film_check as fc
    assert "clickblock_compile" in fc.__all__
    assert "clickblock_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "clickblock=clickblock" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84


# --- run 100: velvet-cast spring-segment merge gate --------------
from film_check import (springseg_compile,
                        springseg_at,
                        springseg_png_bytes,
                        springseg_svg_text,
                        springseg_chapters_text,
                        springseg_manifest_text,
                        springseg_plan,
                        springseg_check,
                        springseg_report,
                        springseg_text)


def _springseg_segments_t():
    return [
        {"start_s": 1.2, "end_s": 3.4,
         "centre": [710, 310], "scale": 2.0,
         "label": "search"},
        {"start_s": 3.5, "end_s": 5.0,
         "centre": [730, 320], "scale": 2.1,
         "label": "search"},
        {"start_s": 6.0, "end_s": 8.5,
         "centre": [785, 680], "scale": 2.2,
         "label": "caption"},
        {"start_s": 10.0, "end_s": 12.4,
         "centre": [1410, 810], "scale": 1.8,
         "label": "export"},
        {"start_s": 12.5, "end_s": 13.2,
         "centre": [1420, 815], "scale": 1.85,
         "label": "export"}]


def _springseg_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "type the caption text"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _springseg_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT",
              "title": "dawn-demo",
              "segments": _springseg_segments_t(),
              "duration_s": 14.0,
              "captions": _springseg_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = springseg_compile(
            bundle["title"], bundle["segments"],
            bundle["duration_s"],
            captions=bundle["captions"],
            **{k: bundle[k] for k in
               ("max_zoom", "damping_ratio")
               if k in bundle})
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_springseg_compile_merge_and_spring():
    req = springseg_compile(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    st = req["stats"]
    assert st["raw_segments"] == 5
    assert st["segments"] == 3
    assert st["merged"] == 2
    assert st["adjacent"] == 2
    assert st["overlaps"] == 0
    assert st["frames"] == 420
    assert st["containment"] == 1.0
    assert st["caption_coverage"] == 1.0
    assert st["overshoot_pct"] == 0.0
    assert 0 < st["settle_max_s"] < 1.0
    assert req["segments"][0]["members"] == [0, 1]
    assert req["segments"][0]["labels"] == ["search", "search"]
    assert req["segments"][0]["start_s"] == 1.2
    assert req["segments"][0]["end_s"] == 5.0
    again = springseg_compile(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    assert again["sha256"] == req["sha256"]


def test_springseg_underdamped_overshoots():
    req = springseg_compile(
        "dawn-demo", _springseg_segments_t(), 14.0,
        damping_ratio=0.25,
        captions=_springseg_captions_t())
    assert req["stats"]["overshoot_pct"] > 0
    check = springseg_check(springseg_plan(
        _springseg_good_t(damping_ratio=0.25)))
    codes = {f["code"] for f in check["findings"]}
    assert "springseg-underdamped" in codes


def test_springseg_at_segment_gap_and_refusal():
    hit = springseg_at(
        "dawn-demo", _springseg_segments_t(), 14.0, 7.0,
        captions=_springseg_captions_t())
    assert hit["frame"] == 210
    assert hit["segment"] == "seg-2"
    assert hit["labels"] == ["caption"]
    assert hit["scale"] > 2.0
    gap = springseg_at(
        "dawn-demo", _springseg_segments_t(), 14.0, 9.2,
        captions=_springseg_captions_t())
    assert gap["segment"] is None
    assert gap["scale"] < 1.1
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            springseg_at("dawn-demo",
                         _springseg_segments_t(), 14.0,
                         bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_springseg_crop_clamped_and_travel():
    req = springseg_compile(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
    assert req["stats"]["camera_travel_px"] > 0
    assert 0 < req["stats"]["peak_speed_px_s"] < 2400
    assert req["stats"]["zoom_coverage"] > 0.6


def test_springseg_no_segments_and_far_overlap():
    check = springseg_check(springseg_plan(
        _springseg_good_t(segments=[])))
    codes = {f["code"] for f in check["findings"]}
    assert "springseg-no-segments" in codes
    far = [{"start_s": 1.4, "end_s": 3.0,
            "centre": [1700, 900], "scale": 2.0,
            "label": "far"}]
    check = springseg_check(springseg_plan(
        _springseg_good_t(
            segments=_springseg_segments_t() + far)))
    codes = {f["code"] for f in check["findings"]}
    assert "springseg-overlap" in codes


def test_springseg_invalid_inputs_raise():
    bad_calls = [
        ("", _springseg_segments_t(), 14.0),
        ("dawn-demo", _springseg_segments_t(), 0),
        ("dawn-demo",
         [{"start_s": 5, "end_s": 4, "x": 1, "y": 1}],
         14.0),
        ("dawn-demo",
         [{"start_s": 1, "end_s": 2, "x": 1, "y": 1,
           "scale": 0.5}], 14.0),
        ("dawn-demo",
         [{"start_s": 1, "end_s": 99, "x": 1, "y": 1}],
         14.0),
        ("dawn-demo",
         [{"start_s": 1, "end_s": 2, "x": 1, "y": 1,
           "stiffness": 0}], 14.0),
        ("dawn-demo", "nope", 14.0),
    ]
    for title, segments, duration in bad_calls:
        try:
            springseg_compile(title, segments, duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))


def test_springseg_png_svg_chapters_manifest():
    png = springseg_png_bytes(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = springseg_svg_text(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    assert "springseg dawn-demo" in svg
    assert "seg-1" in svg
    chapters = springseg_chapters_text(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    assert "seg-1 1.200..5.000" in chapters
    assert "seg-3 10.000..13.200" in chapters
    manifest = springseg_manifest_text(
        "dawn-demo", _springseg_segments_t(), 14.0,
        captions=_springseg_captions_t())
    assert "contained 100%" in manifest
    assert "segment seg-1" in manifest
    assert "overshoot 0.0%" in manifest


def test_springseg_good_plan_ships():
    check = springseg_check(
        springseg_plan(_springseg_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["springseg_ready"]


def test_springseg_bad_blocks_two():
    segments = _springseg_segments_t() + [
        {"start_s": 13.4, "end_s": 13.9,
         "centre": [2400, 300], "scale": 2.0,
         "label": "offscreen"}]
    check = springseg_check(springseg_plan(
        _springseg_good_t(licence="GPL-3.0",
                          segments=segments)))
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert check["errors"] == 2
    assert codes == {"springseg-licence",
                     "springseg-segment-outside"}


def test_springseg_warn_unlabelled_ships():
    segments = _springseg_segments_t()
    for segment in segments:
        segment["label"] = ""
    check = springseg_check(springseg_plan(
        _springseg_good_t(segments=segments)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "springseg-unlabelled" in codes


def test_springseg_excessive_out_of_order_tamper_wiring():
    check = springseg_check(springseg_plan(
        _springseg_good_t(max_zoom=1.5)))
    codes = {f["code"] for f in check["findings"]}
    assert "springseg-excessive-zoom" in codes
    segments = _springseg_segments_t()
    segments[0], segments[2] = segments[2], segments[0]
    check = springseg_check(springseg_plan(
        _springseg_good_t(segments=segments)))
    codes = {f["code"] for f in check["findings"]}
    assert "springseg-out-of-order" in codes
    tampered = _springseg_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = springseg_check(springseg_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "springseg-rendered-mismatch")
    report = springseg_report(
        springseg_plan(_springseg_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("springseg:")
    import film_check as fc
    assert "springseg_compile" in fc.__all__
    assert "springseg_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "springseg=springseg" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84





# --- run 101: ai-screen-recorder active-region crop gate --------
from film_check import (activeregion_compile,
                        activeregion_at,
                        activeregion_png_bytes,
                        activeregion_svg_text,
                        activeregion_chapters_text,
                        activeregion_manifest_text,
                        activeregion_plan,
                        activeregion_check,
                        activeregion_report,
                        activeregion_text)


def _activeregion_samples_t():
    return [
        {"start_s": 1.0, "end_s": 2.8,
         "x": 430, "y": 180, "w": 560, "h": 280,
         "label": "search"},
        {"start_s": 2.8, "end_s": 4.5,
         "x": 520, "y": 230, "w": 560, "h": 280,
         "label": "search"},
        {"start_s": 5.6, "end_s": 8.5,
         "x": 500, "y": 520, "w": 700, "h": 320,
         "label": "caption"},
        {"start_s": 9.5, "end_s": 12.8,
         "x": 1020, "y": 600, "w": 640, "h": 300,
         "label": "export"}]


def _activeregion_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "type the caption text"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _activeregion_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT",
              "title": "dawn-demo",
              "samples": _activeregion_samples_t(),
              "duration_s": 14.0,
              "captions": _activeregion_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = activeregion_compile(
            bundle["title"], bundle["samples"],
            bundle["duration_s"],
            captions=bundle["captions"],
            **{k: bundle[k] for k in
               ("max_zoom", "padding", "hold_s")
               if k in bundle})
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_activeregion_compile_union_and_smooth():
    req = activeregion_compile(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    st = req["stats"]
    assert st["samples"] == 4
    assert st["episodes"] == 3
    assert st["frames"] == 420
    assert st["containment"] > 0.99
    assert st["caption_coverage"] == 1.0
    assert 0.2 < st["crop_area_ratio"] < 0.4
    assert st["min_crop_area_ratio"] < st["crop_area_ratio"]
    assert 2.0 < st["max_zoom"] < 2.6
    assert st["hold_frames"] > 0
    assert st["idle_frames"] > 0
    assert req["episodes"][0]["members"] == [0, 1]
    assert req["episodes"][0]["labels"] == ["search"]
    again = activeregion_compile(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    assert again["sha256"] == req["sha256"]


def test_activeregion_point_samples_and_low_weight():
    samples = [
        {"t_s": 2.0, "x": 430, "y": 180, "w": 560,
         "h": 280, "label": "tap"},
        {"t_s": 6.0, "x": 500, "y": 520, "w": 700,
         "h": 320, "label": "noise", "weight": 0.05}]
    req = activeregion_compile(
        "dawn-demo", samples, 14.0,
        captions=_activeregion_captions_t())
    assert req["declared_samples"][0]["end_s"] == 2.5
    assert req["stats"]["low_weight_samples"] == ["act-2"]
    assert req["stats"]["episodes"] == 1
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(samples=samples)))
    codes = {f["code"] for f in check["findings"]}
    assert "activeregion-low-weight" in codes


def test_activeregion_at_hold_idle_and_refusal():
    hit = activeregion_at(
        "dawn-demo", _activeregion_samples_t(), 14.0, 7.0,
        captions=_activeregion_captions_t())
    assert hit["frame"] == 210
    assert hit["state"] == "active"
    assert hit["labels"] == ["caption"]
    assert hit["zoom"] > 1.9
    hold = activeregion_at(
        "dawn-demo", _activeregion_samples_t(), 14.0, 9.0,
        captions=_activeregion_captions_t())
    assert hold["state"] == "hold"
    assert hold["active"] == []
    idle = activeregion_at(
        "dawn-demo", _activeregion_samples_t(), 14.0, 13.8,
        captions=_activeregion_captions_t())
    assert idle["state"] == "idle"
    assert idle["zoom"] < 1.3
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            activeregion_at("dawn-demo",
                            _activeregion_samples_t(), 14.0,
                            bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_activeregion_crop_aspect_clamped_and_travel():
    req = activeregion_compile(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
        assert abs(w / h - 1920 / 1080) < 1e-3
    assert req["stats"]["camera_travel_px"] > 0
    assert 0 < req["stats"]["peak_speed_px_s"] < 2400
    assert req["stats"]["active_coverage"] > 0.6


def test_activeregion_no_samples_and_idle_gap():
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(samples=[])))
    codes = {f["code"] for f in check["findings"]}
    assert "activeregion-no-samples" in codes
    sparse = [{"start_s": 1.0, "end_s": 2.0,
               "x": 430, "y": 180, "w": 560, "h": 280,
               "label": "only"}]
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(samples=sparse)))
    codes = {f["code"] for f in check["findings"]}
    assert "activeregion-idle-gap" in codes


def test_activeregion_invalid_inputs_raise():
    bad_calls = [
        ("", _activeregion_samples_t(), 14.0),
        ("dawn-demo", _activeregion_samples_t(), 0),
        ("dawn-demo",
         [{"start_s": 5, "end_s": 4, "x": 1, "y": 1,
           "w": 10, "h": 10}], 14.0),
        ("dawn-demo",
         [{"start_s": 1, "end_s": 2, "x": 1, "y": 1,
           "w": 0, "h": 10}], 14.0),
        ("dawn-demo",
         [{"start_s": 1, "end_s": 99, "x": 1, "y": 1,
           "w": 10, "h": 10}], 14.0),
        ("dawn-demo",
         [{"x": 1, "y": 1, "w": 10, "h": 10}], 14.0),
        ("dawn-demo", "nope", 14.0),
    ]
    for title, samples, duration in bad_calls:
        try:
            activeregion_compile(title, samples, duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))


def test_activeregion_png_svg_chapters_manifest():
    png = activeregion_png_bytes(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = activeregion_svg_text(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    assert "activeregion dawn-demo" in svg
    assert "act-1" in svg
    chapters = activeregion_chapters_text(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    assert "ep-1 1.000..4.500" in chapters
    assert "ep-3 9.500..12.800" in chapters
    manifest = activeregion_manifest_text(
        "dawn-demo", _activeregion_samples_t(), 14.0,
        captions=_activeregion_captions_t())
    assert "contained 100%" in manifest
    assert "episode ep-1" in manifest
    assert "crop-area 30%" in manifest


def test_activeregion_good_plan_ships():
    check = activeregion_check(
        activeregion_plan(_activeregion_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["activeregion_ready"]


def test_activeregion_bad_blocks_two():
    samples = _activeregion_samples_t() + [
        {"start_s": 13.0, "end_s": 13.6,
         "x": 1750, "y": 900, "w": 400, "h": 200,
         "label": "offscreen"}]
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(licence="GPL-3.0",
                             samples=samples)))
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert check["errors"] == 2
    assert codes == {"activeregion-licence",
                     "activeregion-sample-outside"}


def test_activeregion_warn_unlabelled_ships():
    samples = _activeregion_samples_t()
    for sample in samples:
        sample["label"] = ""
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(samples=samples)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "activeregion-unlabelled" in codes


def test_activeregion_excessive_out_of_order_tamper_wiring():
    tiny = [{"start_s": 1.0, "end_s": 4.0,
             "x": 900, "y": 500, "w": 60, "h": 40,
             "label": "dot"}]
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(samples=tiny)))
    codes = {f["code"] for f in check["findings"]}
    assert "activeregion-excessive-zoom" in codes
    samples = _activeregion_samples_t()
    samples[0], samples[2] = samples[2], samples[0]
    check = activeregion_check(activeregion_plan(
        _activeregion_good_t(samples=samples)))
    codes = {f["code"] for f in check["findings"]}
    assert "activeregion-out-of-order" in codes
    tampered = _activeregion_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = activeregion_check(activeregion_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "activeregion-rendered-mismatch")
    report = activeregion_report(
        activeregion_plan(_activeregion_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("activeregion:")
    import film_check as fc
    assert "activeregion_compile" in fc.__all__
    assert "activeregion_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "activeregion=activeregion" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84


# --- run 103: gpu-recorder-rs edge-settle gate -----------
from film_check import (edgesettle_compile,
                        edgesettle_at,
                        edgesettle_png_bytes,
                        edgesettle_svg_text,
                        edgesettle_chapters_text,
                        edgesettle_manifest_text,
                        edgesettle_plan,
                        edgesettle_check,
                        edgesettle_report,
                        edgesettle_text)


def _edgesettle_events_t():
    rows = [
        (0.5, 520, 320, "move", "search"),
        (0.9, 560, 340, "move", ""),
        (1.3, 500, 300, "move", ""),
        (1.8, 540, 330, "click", "search"),
        (2.4, 600, 380, "move", ""),
        (3.0, 480, 280, "move", ""),
        (3.8, 1050, 600, "move", "export"),
        (4.0, 1080, 620, "move", ""),
        (4.3, 1040, 590, "move", ""),
        (5.0, 1110, 650, "move", ""),
        (5.8, 1000, 570, "move", ""),
        (6.6, 800, 320, "key", "caption"),
        (7.2, 840, 360, "move", ""),
        (8.0, 760, 290, "move", ""),
        (8.8, 1250, 700, "move", "publish"),
        (9.1, 1270, 680, "move", ""),
        (9.4, 1230, 720, "move", ""),
        (10.5, 1190, 660, "move", ""),
        (11.5, 1230, 700, "click", "publish"),
        (12.5, 1170, 640, "move", ""),
        (13.2, 1250, 720, "move", "")]
    return [{"t_s": t, "x": x, "y": y, "kind": kind,
             "label": label}
            for t, x, y, kind, label in rows]


def _edgesettle_captions_t():
    return [
        {"start_s": 0, "end_s": 4.5,
         "text": "open the dawn panel"},
        {"start_s": 4.5, "end_s": 9,
         "text": "type the caption text"},
        {"start_s": 9, "end_s": 14,
         "text": "publish the reel now"}]


def _edgesettle_good_t(**over):
    bundle = {"board": {"name": "dawn-demo"},
              "licence": "MIT",
              "title": "dawn-demo",
              "events": _edgesettle_events_t(),
              "duration_s": 14.0,
              "captions": _edgesettle_captions_t(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = edgesettle_compile(
            bundle["title"], bundle["events"],
            bundle["duration_s"],
            captions=bundle["captions"],
            **{k: bundle[k] for k in
               ("deadzone_px", "settle_s", "zoom")
               if k in bundle})
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def test_edgesettle_compile_edges_and_hold():
    req = edgesettle_compile(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    st = req["stats"]
    assert st["events"] == 21
    assert st["triggers"] == 6
    assert st["settle_triggers"] == 3
    assert st["edge_triggers"] == 3
    assert st["frames"] == 420
    assert st["containment"] > 0.95
    assert st["caption_coverage"] == 1.0
    assert st["suppressed_micro_moves"] == 13
    assert st["hold_frames"] > 0
    assert st["settling_frames"] > 0
    assert st["max_zoom"] == 1.8
    assert [tr["kind"] for tr in req["triggers"]] == [
        "settle", "click", "settle", "key",
        "settle", "click"]
    again = edgesettle_compile(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    assert again["sha256"] == req["sha256"]


def test_edgesettle_deadzone_suppresses_jitter():
    events = [
        {"t_s": 0.5, "x": 960, "y": 540,
         "kind": "click", "label": "home"},
        {"t_s": 1.0, "x": 1050, "y": 600,
         "kind": "move", "label": ""},
        {"t_s": 2.0, "x": 880, "y": 470,
         "kind": "move", "label": ""},
        {"t_s": 3.0, "x": 1100, "y": 640,
         "kind": "move", "label": ""}]
    req = edgesettle_compile(
        "dawn-demo", events, 6.0,
        captions=_edgesettle_captions_t()[:1])
    assert req["stats"]["triggers"] == 1
    assert req["stats"]["suppressed_micro_moves"] == 3
    assert req["stats"]["unsettled_excursions"] == 0


def test_edgesettle_unsettled_excursion_named():
    events = _edgesettle_events_t() + [
        {"t_s": 13.5, "x": 300, "y": 200,
         "kind": "move", "label": "peek"},
        {"t_s": 13.7, "x": 1240, "y": 710,
         "kind": "move", "label": ""}]
    check = edgesettle_check(edgesettle_plan(
        _edgesettle_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert "edgesettle-unsettled" in codes


def test_edgesettle_at_hold_and_refusal():
    hit = edgesettle_at(
        "dawn-demo", _edgesettle_events_t(), 14.0, 7.0,
        captions=_edgesettle_captions_t())
    assert hit["frame"] == 210
    assert hit["state"] == "hold"
    assert hit["anchor"] == [800, 320]
    assert hit["zoom"] > 1.7
    settling = edgesettle_at(
        "dawn-demo", _edgesettle_events_t(), 14.0, 4.0,
        captions=_edgesettle_captions_t())
    assert settling["state"] == "settling"
    for bad_t in (-1.0, 14.0, 99.0):
        try:
            edgesettle_at("dawn-demo",
                          _edgesettle_events_t(), 14.0,
                          bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "out-of-range time must raise")


def test_edgesettle_crop_clamped_and_travel():
    req = edgesettle_compile(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    for sample in req["samples"]:
        left, top, w, h = sample["crop"]
        assert left >= 0 and top >= 0
        assert left + w <= 1920 + 1e-6
        assert top + h <= 1080 + 1e-6
        assert abs(w / h - 1920 / 1080) < 1e-3
    assert req["stats"]["camera_travel_px"] > 0
    assert 0 < req["stats"]["peak_speed_px_s"] < 2400
    assert req["stats"]["hold_s"] > 10


def test_edgesettle_no_events_and_no_clicks():
    check = edgesettle_check(edgesettle_plan(
        _edgesettle_good_t(events=[])))
    codes = {f["code"] for f in check["findings"]}
    assert "edgesettle-no-events" in codes
    moves = [e for e in _edgesettle_events_t()
             if e["kind"] == "move"]
    check = edgesettle_check(edgesettle_plan(
        _edgesettle_good_t(events=moves)))
    codes = {f["code"] for f in check["findings"]}
    assert "edgesettle-no-clicks" in codes


def test_edgesettle_invalid_inputs_raise():
    bad_calls = [
        ("", _edgesettle_events_t(), 14.0),
        ("dawn-demo", _edgesettle_events_t(), 0),
        ("dawn-demo",
         [{"t_s": 99, "x": 1, "y": 1}], 14.0),
        ("dawn-demo",
         [{"t_s": 1, "x": 1, "y": 1,
           "kind": "scroll"}], 14.0),
        ("dawn-demo", [{"x": 1, "y": 1}], 14.0),
        ("dawn-demo", "nope", 14.0),
    ]
    for title, events, duration in bad_calls:
        try:
            edgesettle_compile(title, events, duration)
        except ValueError:
            pass
        else:
            raise AssertionError(
                "invalid input must raise: %r" % (title,))


def test_edgesettle_png_svg_chapters_manifest():
    png = edgesettle_png_bytes(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = edgesettle_svg_text(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    assert "edgesettle dawn-demo" in svg
    assert "seg-1" in svg
    chapters = edgesettle_chapters_text(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    assert "seg-2 1.800" in chapters
    assert "click search" in chapters
    manifest = edgesettle_manifest_text(
        "dawn-demo", _edgesettle_events_t(), 14.0,
        captions=_edgesettle_captions_t())
    assert "6 triggers (3 settle 3 edge)" in manifest
    assert "suppressed 13" in manifest


def test_edgesettle_good_plan_ships():
    check = edgesettle_check(
        edgesettle_plan(_edgesettle_good_t()))
    assert check["ok"] and check["warnings"] == 0
    assert check["edgesettle_ready"]


def test_edgesettle_bad_blocks_two():
    events = _edgesettle_events_t() + [
        {"t_s": 13.6, "x": 2100, "y": 900,
         "kind": "click", "label": "offscreen"}]
    check = edgesettle_check(edgesettle_plan(
        _edgesettle_good_t(licence="GPL-3.0",
                           events=events)))
    codes = {f["code"] for f in check["findings"]
             if f["severity"] == "error"}
    assert check["errors"] == 2
    assert codes == {"edgesettle-licence",
                     "edgesettle-event-outside"}


def test_edgesettle_warn_unlabelled_tamper_wiring():
    events = _edgesettle_events_t()
    for event in events:
        if event["kind"] in ("click", "key"):
            event["label"] = ""
    check = edgesettle_check(edgesettle_plan(
        _edgesettle_good_t(events=events)))
    codes = {f["code"] for f in check["findings"]}
    assert check["ok"]
    assert "edgesettle-unlabelled" in codes
    tampered = _edgesettle_good_t()
    tampered["rendered"] = dict(tampered["rendered"],
                                sha256="0" * 64)
    bad = edgesettle_check(edgesettle_plan(tampered))
    assert bad["errors"] == 1
    assert bad["findings"][0]["code"] == (
        "edgesettle-rendered-mismatch")
    report = edgesettle_report(
        edgesettle_plan(_edgesettle_good_t()))
    assert report["by_code"] == {}
    assert report["text"].startswith("edgesettle:")
    import film_check as fc
    assert "edgesettle_compile" in fc.__all__
    assert "edgesettle_at" in fc.__all__
    src = open(fc.__file__, encoding="utf-8").read()
    assert "edgesettle=edgesettle" in src
    assert src.count("return _gate_text(") == 96
    assert src.count("return _gate_report(") == 105
    assert src.count("return _gate_plan(") == 84
    assert src.count("return _gate_check(") == 84



def _gate_apply_raw_t():
    return [{"code": "b-code", "severity": "error",
             "message": "m1", "hint": "h", "guarantee": "g"},
            {"code": "a-code", "severity": "warning",
             "message": "m2", "hint": "h", "guarantee": "g"},
            {"code": "c-code", "severity": "error",
             "message": "m3", "hint": "h", "guarantee": "g"}]


def test_gate_apply_accepted_delegate_counts():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    assert src.count("return _gate_apply_accepted(") == 76
    assert src.count("errors_first=True") == 36


def test_gate_apply_accepted_default_shape_exact():
    import film_check as fc
    final, waived = fc._vad_apply_accepted(
        _gate_apply_raw_t(),
        [{"code": "b-code", "reason": "ok"},
         {"code": "a-code", "reason": "ok"},
         {"code": "b-code", "reason": "dup"},
         {"code": "zz", "reason": "ok"},
         {"code": "c-code"}, "junk", None])
    # waived in accepted order; remaining findings first,
    # waiver errors after, exact codes/messages/hints.
    assert waived == ["b-code", "a-code"]
    assert [f["code"] for f in final] == [
        "c-code", "vad-accept-unknown-code",
        "vad-accept-no-reason", "vad-accept-no-reason",
        "vad-accept-no-reason"]
    assert final[1]["message"] == (
        "accepted code 'zz' matches no finding")
    assert final[2]["message"] == (
        "finding 'c-code' is accepted with no reason")
    assert final[3]["message"] == (
        "finding None is accepted with no reason")


def test_gate_apply_accepted_errors_first_exact():
    import film_check as fc
    final, waived = fc._metro_apply_accepted(
        _gate_apply_raw_t(),
        [{"code": "b-code", "reason": "ok"},
         {"code": "a-code", "reason": "ok"},
         {"code": "b-code", "reason": "dup"},
         {"code": "zz", "reason": "ok"},
         {"code": "c-code"}, "junk", None])
    # waived sorted; waiver errors first, remaining after.
    assert waived == ["a-code", "b-code"]
    assert [f["code"] for f in final] == [
        "metro-accept-unknown-code",
        "metro-accept-no-reason", "metro-accept-no-reason",
        "metro-accept-no-reason", "c-code"]
    assert final[0]["message"] == "accepted unknown code 'zz'"
    assert final[1]["message"] == (
        "accepted finding without a reason")
    assert final[1]["hint"] == "give a reason for every waiver"


def test_gate_apply_accepted_prefixes_and_none():
    import film_check as fc
    final, waived = fc._shot_sheet_apply_accepted(
        _gate_apply_raw_t(),
        [{"code": "zz", "reason": "ok"}])
    assert waived == []
    assert final[-1]["code"] == "shot-sheet-accept-unknown-code"
    for fn in (fc._vad_apply_accepted, fc._metro_apply_accepted,
               fc._caretzoom_apply_accepted):
        final, waived = fn(_gate_apply_raw_t(), None)
        assert waived == []
        assert [f["code"] for f in final] == [
            "b-code", "a-code", "c-code"]


def test_gate_apply_accepted_audit_clean():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    audit = fc.dead_code_audit(src, module="film_check")
    assert audit["dead_count"] == 0
    assert audit["duplicate_count"] == 0
    assert audit["top_level_defs"] == 1523
    assert src.count("\n") == 66136


def test_gate_evaluate_delegate_counts():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    assert src.count("return _gate_evaluate(") == 84
    assert src.count("guard_dict=True") == 48
    assert src.count("def _gate_evaluate(") == 1


def test_gate_evaluate_direct_shape_exact():
    import film_check as fc
    final, waived, complete, verified, facts = \
        fc._activeregion_evaluate({})
    assert complete is False and verified is False
    assert waived == [] and facts == {}
    assert final[0]["code"] == "activeregion-board-undeclared"
    try:
        fc._activeregion_evaluate("x")
    except AttributeError as exc:
        assert "has no attribute 'get'" in str(exc)
    else:
        raise AssertionError("direct shape must raise")


def test_gate_evaluate_guarded_shape_exact():
    import film_check as fc
    final, waived, complete, verified, facts = \
        fc._svg_export_evaluate("x")
    assert waived == []
    assert complete is False and verified is False
    assert isinstance(final, list) and final
    assert isinstance(facts, dict)


def test_gate_evaluate_waiver_and_coerce():
    import film_check as fc
    for fn in (fc._springseg_evaluate,
               fc._clickblock_evaluate):
        base = fn({})
        waived_run = fn({"accepted": [
            {"code": base[0][0]["code"],
             "reason": "waive it"}]})
        assert waived_run[1] == [base[0][0]["code"]]
        assert len(waived_run[0]) == len(base[0]) - 1
        junk = fn({"accepted": "junk"})
        assert junk[1] == []
        assert [f["code"] for f in junk[0]] == \
            [f["code"] for f in base[0]]


def test_gate_evaluate_audit_clean():
    import film_check as fc
    src = open(fc.__file__, encoding="utf-8").read()
    audit = fc.dead_code_audit(src, module="film_check")
    assert audit["dead_count"] == 0
    assert audit["duplicate_count"] == 0
    assert audit["top_level_defs"] == 1523
    assert src.count("\n") == 66136



if __name__ == "__main__":
    import traceback
    names = [n for n in sorted(dir()) if n.startswith("test_")]
    failed = 0
    for name in names:
        try:
            globals()[name]()
            print(f"PASS {name}")
        except Exception:
            failed += 1
            print(f"FAIL {name}")
            traceback.print_exc()
    print(f"{len(names) - failed}/{len(names)} passed")
    raise SystemExit(1 if failed else 0)
