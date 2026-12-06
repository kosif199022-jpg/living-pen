"""Tests for film_pipeline governance (v2 additions).

Run: python3 -m pytest test_film_pipeline_v2.py
or: python3 test_film_pipeline_v2.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_pipeline import (  # noqa: E402
    ACCEPTANCE_TESTS, AUDIO_FIRST_IMAGE_S, MAX_REVIEW_ROUNDS,
    SAMPLE_SHOT_ID, SHOTBOOK_FACES, frame_zero_poster, image_windows,
    keep_flag, layout_rhythm_check, make_shot, make_shotbook,
    make_storyboard, never_put_back, one_hero_per_line,
    run_three_tests, sample_shot_gate, segmented_master_plan,
    shotbook_entry, silence_before_hit, time_forward_ok,
    triple_acceptance, directions_gate, versioned_revision,
)


def _board():
    shots = [make_shot("s01", "Hook", 8.0, poster=True),
             make_shot("s02", "Body", 16.0),
             make_shot("s03", "Payoff", 8.0)]
    return make_storyboard("Test film", shots, fps=24)


def _entries():
    return [shotbook_entry("s01", background="sky", subject="hero",
                           text="Hook line",
                           beats=[{"t": 0.0, "anchor": "w0",
                                   "what": "hero enters"}],
                           material="V:hero.mp4", skinning="card->gold"),
            shotbook_entry("s02", material="V:body.mp4"),
            shotbook_entry("s03", material="文")]


def test_shotbook_faces_are_three():
    assert SHOTBOOK_FACES == ("background", "subject", "text")


def test_shotbook_entry_shape():
    e = shotbook_entry("s01", background="sky", subject="hero",
                       text="line", material="V:x.mp4")
    assert e["faces"] == {"background": "sky", "subject": "hero",
                          "text": "line"}
    assert e["material"] == "V:x.mp4"
    assert e["beats"] == [] and e["unfinished"] == []


def test_make_shotbook_valid():
    sb = make_shotbook(_board(), _entries(),
                       style_sheet={"domain": "history"},
                       sample_shot_id="s01")
    assert sb["valid"] is True and sb["errors"] == []
    assert sb["sample_shot"] == "s01"
    assert sb["g0_style_sheet"] == {"domain": "history"}


def test_make_shotbook_missing_entry_fails():
    sb = make_shotbook(_board(), _entries()[:2])
    assert sb["valid"] is False
    assert any("s03" in e for e in sb["errors"])


def test_make_shotbook_unknown_entry_fails():
    entries = _entries() + [shotbook_entry("s99")]
    sb = make_shotbook(_board(), entries)
    assert sb["valid"] is False


def test_sample_shot_gate_passes_when_approved_and_only_sample():
    sb = make_shotbook(_board(), _entries())
    gate = sample_shot_gate(sb, True, ["s01"])
    assert gate["passed"] is True and gate["reasons"] == []


def test_sample_shot_gate_blocks_unapproved():
    sb = make_shotbook(_board(), _entries())
    gate = sample_shot_gate(sb, False, ["s01"])
    assert gate["passed"] is False
    assert any("not approved" in r for r in gate["reasons"])


def test_sample_shot_gate_blocks_build_ahead():
    sb = make_shotbook(_board(), _entries())
    gate = sample_shot_gate(sb, True, ["s01", "s02"])
    assert gate["passed"] is False
    assert any("s02" in r for r in gate["reasons"])


def test_directions_gate_needs_three_and_treatment():
    assert directions_gate([{"name": "a"}, {"name": "b"}, {"name": "c"}],
                           "treatment text")["passed"] is True
    bad = directions_gate([{"name": "a"}], "")
    assert bad["passed"] is False
    assert bad["directions"] == 1 and bad["treatment_chars"] == 0


def test_triple_acceptance_passes():
    gates = [{"name": "motion", "passed": True},
             {"name": "beat", "passed": True}]
    rounds = [{"reviewer": "independent", "p0_p1_fixed": True}]
    out = triple_acceptance(gates, rounds)
    assert out["accepted"] is True and out["rounds"] == 1


def test_triple_acceptance_rejects_self_review():
    out = triple_acceptance([{"name": "m", "passed": True}],
                            [{"reviewer": "self", "p0_p1_fixed": True}])
    assert out["accepted"] is False
    assert any("self-review" in r for r in out["reasons"])


def test_triple_acceptance_rejects_failed_gate_and_unfixed_p0():
    out = triple_acceptance([{"name": "m", "passed": False}],
                            [{"reviewer": "independent",
                              "p0_p1_fixed": False}])
    assert out["accepted"] is False
    assert len(out["reasons"]) == 2


def test_triple_acceptance_cap_is_three_rounds():
    assert MAX_REVIEW_ROUNDS == 3
    rounds = [{"reviewer": "independent", "p0_p1_fixed": True}] * 4
    out = triple_acceptance([{"name": "m", "passed": True}], rounds)
    assert out["accepted"] is False
    assert any("cap 3" in r for r in out["reasons"])


def test_segmented_master_plan_frame_count():
    plan = segmented_master_plan(_board())
    assert plan["frame_count_ok"] is True
    assert plan["total_frames"] == 32 * 24  # 32 s at 24 fps
    assert plan["expected_frames"] == 768
    assert len(plan["segments"]) == 3
    assert plan["audio"] == "whole-track-once"
    assert all(s["process"] == "single" for s in plan["segments"])
    assert plan["segments"][0]["frames"] == 192


def test_frame_zero_poster():
    assert frame_zero_poster(_board()) == {"ok": True, "shot_id": "s01",
                                           "poster": True}
    board = make_storyboard("X", [make_shot("s01", "Hook", 4.0)])
    assert frame_zero_poster(board)["ok"] is False


def test_three_tests_names():
    assert ACCEPTANCE_TESTS == ("is-it-this-product", "energy-shape",
                                "is-any-stretch-a-slide")


def test_run_three_tests_all_pass():
    out = run_three_tests(True, True, False)
    assert out["passed"] is True and out["failed"] == []


def test_run_three_tests_stretch_slide_fails():
    out = run_three_tests(True, True, True)
    assert out["passed"] is False
    assert out["failed"] == ["is-any-stretch-a-slide"]
    assert out["tests"]["is-any-stretch-a-slide"] is False


def test_versioned_revision_paths():
    assert versioned_revision("film1", 1) == {
        "film_id": "film1", "revision": 1, "previous_revision": None,
        "path": "film1/rev01"}
    rev2 = versioned_revision("film1", 2, previous_revision=1)
    assert rev2["path"] == "film1/rev02"
    assert rev2["previous_revision"] == 1


def test_versioned_revision_wrong_previous_raises():
    try:
        versioned_revision("film1", 3, previous_revision=1)
    except ValueError:
        return
    raise AssertionError("wrong previous revision accepted")


def test_keep_flag_dedupes_and_sorts():
    out = keep_flag(["b", "a", "a"], ["x", "x"])
    assert out == {"kept": ["a", "b"], "flagged": ["x"]}


def test_never_put_back():
    assert never_put_back(["old-line", "bad-card"], "old-line") is True
    assert never_put_back(["old-line"], "new-line") is False


def test_silence_before_hit():
    assert silence_before_hit(10.0) == (9.5, 10.0)
    assert silence_before_hit(0.2) == (0.0, 0.2)
    assert silence_before_hit(10.0, silence_s=1.0) == (9.0, 10.0)


def test_image_windows_eight_seconds():
    assert AUDIO_FIRST_IMAGE_S == 8.0
    assert image_windows(24.0) == [(0.0, 8.0), (8.0, 16.0), (16.0, 24.0)]
    assert image_windows(20.0) == [(0.0, 8.0), (8.0, 16.0), (16.0, 20.0)]
    assert image_windows(4.0) == [(0.0, 4.0)]


def test_one_hero_per_line():
    ok = one_hero_per_line([{"line": "a", "heroes": ["hero"]},
                            {"line": "b", "heroes": []}])
    assert ok["ok"] is True
    bad = one_hero_per_line([{"line": "a", "heroes": ["h1", "h2"]}])
    assert bad["ok"] is False and len(bad["violations"]) == 1


def test_time_forward_ok():
    assert time_forward_ok([{"t": 0.0}, {"t": 1.5}, {"t": 1.5},
                            {"t": 3.0}])["ok"] is True
    bad = time_forward_ok([{"t": 2.0}, {"t": 1.0}])
    assert bad["ok"] is False


def test_layout_rhythm_card_three_in_a_row():
    shots = [{"card": "c1", "host_form": "chip", "material_container": "bed",
              "broll": "b1"},
             {"card": "c1", "host_form": "half", "material_container": "bed",
              "broll": "b2"},
             {"card": "c1", "host_form": "chip", "material_container": "bed",
              "broll": "b3"}]
    out = layout_rhythm_check(shots)
    assert out["ok"] is False
    assert any("3 shots in a row" in v for v in out["violations"])


def test_layout_rhythm_card_over_one_third():
    shots = []
    for i in range(6):
        shots.append({"card": "c1" if i < 3 else "c%d" % i,
                      "host_form": "chip" if i % 2 else "half",
                      "material_container": "bed" if i % 2 else "cell",
                      "broll": "b%d" % i})
    out = layout_rhythm_check(shots)
    assert out["ok"] is False
    assert any("> 1/3" in v for v in out["violations"])


def test_layout_rhythm_no_change_every_three():
    shots = [{"card": "c%d" % i, "host_form": "chip",
              "material_container": "bed", "broll": "b%d" % i}
             for i in range(3)]
    out = layout_rhythm_check(shots)
    assert out["ok"] is False
    assert any("neither host form nor material container changes" in v
               for v in out["violations"])


def test_layout_rhythm_adjacent_broll():
    shots = [{"card": "c1", "host_form": "chip",
              "material_container": "bed", "broll": "same"},
             {"card": "c2", "host_form": "half",
              "material_container": "cell", "broll": "same"}]
    out = layout_rhythm_check(shots)
    assert out["ok"] is False
    assert any("adjacent" in v for v in out["violations"])


def test_layout_rhythm_clean_passes():
    shots = [{"card": "c%d" % i,
              "host_form": "chip" if i % 2 else "half",
              "material_container": "bed" if i % 2 else "cell",
              "broll": "b%d" % i} for i in range(6)]
    assert layout_rhythm_check(shots)["ok"] is True



def test_shot_take_plan():
    from film_pipeline import shot_take_plan, TAKE_CHAIN_STAGES
    full={s:True for s in TAKE_CHAIN_STAGES}
    r=shot_take_plan([{"shot":"s1","stages":full},
                      {"shot":"s2","stages":{**full,"continuity":False}},
                      {"shot":"s3","stages":{"cinematographer":True}}])
    assert not r["ok"] and r["approved"]==("s1",)
    assert r["entries"][1]["retake_from"]=="continuity"
    assert r["entries"][2]["pending"]==("renderer","critic","continuity")

def test_edit_decision_plan():
    from film_pipeline import edit_decision_plan
    r=edit_decision_plan([{"shot":"s1","duration_s":2.5,"approved":True},
                          {"shot":"s2","duration_s":3,"approved":False},
                          {"shot":"s3","duration_s":1.5,"approved":True}])
    assert not r["ok"] and r["gaps"]==("s2",) and r["total_s"]==4.0
    assert r["entries"][1]["start_s"]==2.5 and r["entries"][1]["end_s"]==4.0

def test_take_plans_reject_bad():
    from film_pipeline import shot_take_plan, edit_decision_plan
    for fn in (lambda: shot_take_plan([]),
               lambda: shot_take_plan([{"shot":"a","stages":{"bogus":True}}]),
               lambda: shot_take_plan([{"shot":"a"},{"shot":"a"}]),
               lambda: edit_decision_plan([]),
               lambda: edit_decision_plan([{"shot":"a","duration_s":0,"approved":True}])):
        try:
            fn(); raise AssertionError("bad take plan")
        except ValueError: pass



def test_storyboard_canvas_plan():
    from film_pipeline import storyboard_canvas_plan
    r=storyboard_canvas_plan(
        [{"id":"ref","kind":"reference"},{"id":"pv","kind":"previs"},
         {"id":"s1","kind":"shot"},{"id":"n1","kind":"note"}],
        [{"from":"ref","to":"pv"},{"from":"pv","to":"s1"}])
    assert r["order"]==("ref","n1","pv","s1") or r["order"].index("ref")<r["order"].index("pv")<r["order"].index("s1")
    assert r["ancestors"]["s1"]==("ref","pv") and r["orphans"]==("n1",)
    assert r["shots"]==("s1",)

def test_previs_capture_plan():
    from film_pipeline import previs_capture_plan
    r=previs_capture_plan([
        {"shot":"s2","t":4,"views":["a","b","c"],"camera_mode":"follow","source_node":"pv"},
        {"shot":"s1","t":1,"views":["a","b","c","d"],"camera_mode":"look_at","source_node":"pv"}])
    assert not r["ok"] and r["incomplete"]==("s2",)
    assert [e["shot"] for e in r["entries"]]==["s1","s2"]
    assert r["entries"][0]["complete"] and r["entries"][0]["source_node"]=="pv"

def test_canvas_plans_reject_bad():
    from film_pipeline import storyboard_canvas_plan, previs_capture_plan
    for fn in (lambda: storyboard_canvas_plan([],[]),
               lambda: storyboard_canvas_plan([{"id":"a","kind":"bogus"}],[]),
               lambda: storyboard_canvas_plan([{"id":"a","kind":"shot"},{"id":"b","kind":"shot"}],
                   [{"from":"a","to":"b"},{"from":"b","to":"a"}]),
               lambda: storyboard_canvas_plan([{"id":"a","kind":"shot"}],[{"from":"a","to":"x"}]),
               lambda: previs_capture_plan([]),
               lambda: previs_capture_plan([{"shot":"s","t":-1,"views":[],"source_node":"p"}]),
               lambda: previs_capture_plan([{"shot":"s","t":0,"views":["a","a"],"source_node":"p"}]),
               lambda: previs_capture_plan([{"shot":"s","t":0,"views":[],"camera_mode":"bogus","source_node":"p"}])):
        try:
            fn(); raise AssertionError("bad canvas plan")
        except ValueError: pass


def test_runtime_override_plan():
    from film_pipeline import runtime_override_plan
    authored={"fps":24,"stage":{"w":1080,"h":1920},"shots":["a"]}
    r=runtime_override_plan(authored,{"stage":{"w":720},"shots":["a","b"]})
    assert r["effective"]=={"fps":24,"stage":{"w":720,"h":1920},"shots":["a","b"]}
    assert r["changed"]==("shots","stage.w")
    assert authored=={"fps":24,"stage":{"w":1080,"h":1920},"shots":["a"]}
    r["effective"]["stage"]["w"]=1
    assert authored["stage"]["w"]==1080

def test_format_migration_plan():
    from film_pipeline import format_migration_plan
    steps=[{"from":19,"to":20,"name":"add-graph"},{"from":20,"to":21,"name":"bundle"}]
    r=format_migration_plan(19,21,steps)
    assert r["step_count"]==2 and [s["name"] for s in r["steps"]]==["add-graph","bundle"]
    assert format_migration_plan(21,21,steps)["steps"]==[]

def test_override_and_migration_reject_bad():
    from film_pipeline import runtime_override_plan, format_migration_plan
    for fn in (lambda: runtime_override_plan({"fps":24},{"bogus":1}),
               lambda: runtime_override_plan({},{"fps":24}),
               lambda: format_migration_plan(21,19,[]),
               lambda: format_migration_plan(19,21,[{"from":19,"to":20,"name":"x"}]),
               lambda: format_migration_plan(19,20,[{"from":19,"to":19,"name":"x"}]),
               lambda: format_migration_plan(19,21,[{"from":19,"to":20,"name":"a"},
                                                     {"from":19,"to":21,"name":"b"}])):
        try:
            fn(); raise AssertionError("bad override/migration")
        except ValueError: pass



def test_shared_clock_plan():
    from film_pipeline import shared_clock_plan
    r=shared_clock_plan([
        {"name":"anim","kind":"animation","events":[0.0,0.5]},
        {"name":"type","kind":"typography","events":[0.51]},
        {"name":"music","kind":"music","events":[1.0]},
        {"name":"sfx","kind":"sound","events":[]}],fps=24,duration_s=2.0)
    assert r["kinds_present"]==("animation","music","sound","typography")
    assert r["tracks"][0]["events"][1]=={"t":0.5,"frame":12,"drift_s":0.0}
    assert r["tracks"][1]["events"][0]["frame"]==12
    assert r["within_half_frame"] and r["max_abs_drift_s"]<0.02

def test_master_output_plan():
    from film_pipeline import master_output_plan
    r=master_output_plan([
        {"name":"wide","width":1920,"height":1080,"fps":24},
        {"name":"vertical","width":1080,"height":1920,"fps":24}],duration_s=6.0)
    assert r["has_portrait"] and r["has_landscape"]
    assert [o["frames"] for o in r["outputs"]]==[144,144]
    assert r["total_pixel_frames"]==2*1920*1080*144

def test_shared_clock_and_master_reject_bad():
    from film_pipeline import shared_clock_plan, master_output_plan
    for fn in (lambda: shared_clock_plan([],fps=24),
               lambda: shared_clock_plan([{"name":"a","kind":"bogus","events":[]}]),
               lambda: shared_clock_plan([{"name":"a","kind":"music","events":[3.0]}],duration_s=2.0),
               lambda: shared_clock_plan([{"name":"a","kind":"music","events":[]},
                                          {"name":"a","kind":"sound","events":[]}]),
               lambda: master_output_plan([],duration_s=1.0),
               lambda: master_output_plan([{"name":"x","width":1081,"height":1920,"fps":24}],duration_s=1.0),
               lambda: master_output_plan([{"name":"x","width":1080,"height":1920,"fps":0}],duration_s=1.0)):
        try:
            fn(); raise AssertionError("bad clock/master plan")
        except ValueError: pass


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
