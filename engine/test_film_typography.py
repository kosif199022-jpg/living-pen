"""Tests for film_typography (lyric / caption typography rules).

Run: python3 -m pytest test_film_typography.py
or: python3 test_film_typography.py (via the shared runner below).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_typography import (
    KARAOKE_HIGHLIGHT,
    LYRICS_SCROLL_ACTIVE_Y_PX,
    LYRICS_SCROLL_TRAVEL_PX,
    caption_band_9_16,
    caption_qc_plan,
    caption_safe_box,
    check_film_captions,
    check_karaoke_timing,
    clean_caption,
    detect_even_split,
    karaoke_frame,
    kinetic_phrase_check,
    live_lyrics_check,
    live_lyrics_frame,
    live_lyrics_plan,
    min_type_px,
    page_words,
    plain_subtitle,
    pop_scale,
    read_time_s,
    subtitle_format_loss_plan,
    subtitle_min_px,
    validate_caption,
    wrap_caption,
)

_LINES = ["Hold on", "Stay with me", "Through the night",
          "We will find", "The morning light", "Together"]


def test_wrap_caption_basic():
    lines = wrap_caption("one two three four five six seven eight nine ten")
    assert lines == ["one two three four five six seven eight",
                     "nine ten"]
    assert all(len(line) <= 42 for line in lines)


def test_wrap_caption_last_word_stretch():
    # 40 chars + 5-char word = 46: stretches to 46 rather than a lone line.
    lines = wrap_caption("x" * 40 + " " + "y" * 5)
    assert lines == ["x" * 40 + " " + "y" * 5]
    # 40 chars + 11-char word = 52: too far, stays two lines.
    lines = wrap_caption("x" * 40 + " " + "y" * 11)
    assert len(lines) == 2


def test_clean_caption_stutter_and_cutoff():
    assert clean_caption("pro-product is es-- uuum") == "product is"


def test_clean_caption_drawn_out_filler():
    assert clean_caption("hããã da-da, hello") == "da, hello"


def test_clean_caption_self_correction():
    assert clean_caption("get a, an appointment") == "get an appointment"


def test_clean_caption_keeps_voice():
    assert clean_caption("um, this is fine") == "um, this is fine"


def test_plain_subtitle_no_punctuation():
    assert plain_subtitle("Hello, world! It's 3.5 o'clock.") == \
        "Hello world Its 3.5 oclock"


def test_plain_subtitle_hyphen_becomes_space():
    assert plain_subtitle("well-known fact") == "well known fact"


def test_page_words_max_four():
    words = [("a", 0.0, 0.2), ("b", 0.3, 0.5), ("c", 0.6, 0.8),
             ("d", 0.9, 1.1), ("e", 1.2, 1.4)]
    pages = page_words(words)
    assert len(pages) == 2
    assert [w[0] for w in pages[0]] == ["a", "b", "c", "d"]
    assert [w[0] for w in pages[1]] == ["e"]


def test_page_words_gap_breaks_page():
    words = [("a", 0.0, 0.2), ("b", 0.8, 1.0)]
    assert len(page_words(words)) == 2


def test_detect_even_split():
    even = [("hello", 0.0, 0.5), ("world", 0.5, 1.0),
            ("again", 1.0, 1.5)]
    assert detect_even_split(even) is True
    uneven = [("hello", 0.0, 0.3), ("world", 0.3, 1.0),
              ("again", 1.0, 1.2)]
    assert detect_even_split(uneven) is False
    assert detect_even_split([("only", 0.0, 0.5)]) is False
    assert detect_even_split([]) is False


def test_check_karaoke_timing_even_split():
    words = [("hello", 0.0, 0.5), ("world", 0.5, 1.0)]
    violations = check_karaoke_timing(words)
    assert any("even-split" in v for v in violations)


def test_check_karaoke_timing_overlap_and_zero():
    words = [("a", 0.0, 0.6), ("b", 0.5, 0.9), ("c", 1.0, 1.0)]
    violations = check_karaoke_timing(words)
    assert any("before the previous word ends" in v for v in violations)
    assert any("zero/negative duration" in v for v in violations)


def test_check_karaoke_timing_clean():
    words = [("hello", 0.0, 0.3), ("world", 0.3, 0.9)]
    assert check_karaoke_timing(words) == []


def test_pop_scale_starts_at_0_6_and_settles():
    assert pop_scale(0.0) == 0.6
    assert pop_scale(10.0) == 1.0
    assert pop_scale(0.35) == 1.0


def test_pop_scale_overshoots():
    assert pop_scale(0.2) > 1.0


def test_karaoke_frame():
    words = [("hello", 0.0, 0.5), ("world", 0.5, 1.0)]
    frame = karaoke_frame(words, 0.1)
    assert frame["word"] == "hello"
    assert frame["index"] == 0
    assert frame["highlight"] == KARAOKE_HIGHLIGHT
    assert frame["scale"] > 0.6
    assert karaoke_frame(words, 0.5)["word"] == "world"
    assert karaoke_frame(words, 1.5) is None


def test_min_type_px():
    assert abs(min_type_px(1920) - 57.6) < 1e-9
    assert abs(min_type_px(1080) - 32.4) < 1e-9


def test_subtitle_min_px():
    assert abs(subtitle_min_px(1080) - 56.16) < 1e-9
    assert abs(subtitle_min_px(1920) - 99.84) < 1e-9


def test_caption_safe_box():
    assert caption_safe_box(1080, 1920) == (90.0, 260.0, 900.0, 1400.0)


def test_caption_band_9_16():
    assert caption_band_9_16(1920) == (1056.0, 1344.0)


def test_read_time_s():
    assert abs(read_time_s(6) - 2.6) < 1e-9
    assert read_time_s(1) == 1.5


def test_validate_caption_clean():
    caption = {"text": "hello world", "start_s": 0.0, "end_s": 2.0,
               "font_size_px": 60, "last_word_end_s": 1.5,
               "x": 140, "y": 1560, "w": 800, "h": 60}
    assert validate_caption(caption) == []


def test_validate_caption_long_line():
    caption = {"text": "x" * 43, "start_s": 0.0, "end_s": 2.0}
    assert any("43 chars" in v for v in validate_caption(caption))


def test_validate_caption_too_short():
    caption = {"text": "hi", "start_s": 0.0, "end_s": 0.5}
    assert any("0.50s" in v for v in validate_caption(caption))


def test_validate_caption_missing_tail():
    caption = {"text": "hi", "start_s": 0.0, "end_s": 1.1,
               "last_word_end_s": 1.0}
    assert any("tail" in v for v in validate_caption(caption))


def test_validate_caption_type_too_small():
    caption = {"text": "hi", "start_s": 0.0, "end_s": 2.0,
               "font_size_px": 40}
    assert any("under 3%" in v for v in validate_caption(caption))


def test_validate_caption_outside_safe_box():
    caption = {"text": "hi", "start_s": 0.0, "end_s": 2.0,
               "x": 10, "y": 100, "w": 800, "h": 60}
    assert any("safe box" in v for v in validate_caption(caption))


def test_check_film_captions_keyword_pop_cap():
    captions = [{"text": "one", "start_s": 0.0, "end_s": 2.0,
                 "keyword_pop": True} for _ in range(4)]
    res = check_film_captions(captions)
    assert res["keyword_pops"] == 4
    assert any("4 times" in v for v in res["violations"])
    captions = captions[:3]
    res = check_film_captions(captions)
    assert res["keyword_pops"] == 3
    assert res["violations"] == []


def test_kinetic_phrase_check_ok():
    phrases=[{"text":"WORDS","start_s":0.2,"end_s":1.0,"hero_words":[0]},
             {"text":"can MOVE","start_s":1.0,"end_s":2.0,"hero_words":[1]}]
    assert kinetic_phrase_check(phrases)==[]


def test_kinetic_phrase_check_violations():
    phrases=[{"text":"one two three four five","start_s":0.0,"end_s":0.5,
              "hero_words":[0,1]}]
    v=kinetic_phrase_check(phrases)
    assert any("outside 1-4" in x for x in v)
    assert any("hero words" in x for x in v)
    assert any("readable hold" in x for x in v)


def test_kinetic_phrase_check_overlap_and_label():
    phrases=[{"text":"GO","start_s":0.0,"end_s":0.5,"hero_words":[0]},
             {"text":"NOW","start_s":0.4,"end_s":1.4,"hero_words":[0]}]
    v=kinetic_phrase_check(phrases)
    assert any("under 0.8s" in x for x in v)
    assert any("overlaps" in x for x in v)


def test_caption_qc_plan_ok_and_violations():
    ok=[{"text":"hello there","start_s":0.0,"end_s":1.5},
        {"text":"second line","start_s":1.7,"end_s":3.2}]
    r=caption_qc_plan(ok); assert r["ok"] and r["rows"][0]["chars"]==11
    bad=[{"text":"x"*60,"start_s":0.0,"end_s":1.0},
         {"text":"hi","start_s":1.02,"end_s":1.4}]
    v=caption_qc_plan(bad)["violations"]
    assert any("cps over" in x for x in v)
    assert any("line 60" in x for x in v)
    assert any("flickers" in x for x in v)
    assert any("under minimum" in x for x in v)


def test_caption_qc_plan_overlap_and_errors():
    caps=[{"text":"a","start_s":0.0,"end_s":2.0},
          {"text":"b","start_s":1.5,"end_s":3.0}]
    assert any("overlaps" in x for x in caption_qc_plan(caps)["violations"])
    for fn in (lambda: caption_qc_plan([{"text":"a","start_s":1,"end_s":1}]),
               lambda: caption_qc_plan([], max_cps=0)):
        try: fn(); assert False
        except ValueError: pass


def test_subtitle_format_loss_plan():
    feats=["timing","karaoke_sweep","colour"]
    assert subtitle_format_loss_plan(feats,"ass")["lossless"]
    r=subtitle_format_loss_plan(feats,"srt")
    assert r["kept"]==["timing"] and r["lost"]==["colour","karaoke_sweep"]
    for fn in (lambda: subtitle_format_loss_plan(feats,"xyz"),
               lambda: subtitle_format_loss_plan(["nope"],"srt")):
        try: fn(); assert False
        except ValueError: pass


# --------------------------------------------------- live-lyrics scroll
def test_live_lyrics_plan_defaults():
    plan = live_lyrics_plan(_LINES)
    assert plan["step_times"] == [1.6, 2.8, 4.0, 5.2, 6.4]
    assert plan["duration_s"] == 7.6
    assert plan["beat_times"] == plan["step_times"]
    assert plan["active_y_px"] == LYRICS_SCROLL_ACTIVE_Y_PX
    assert plan["travel_px"] == LYRICS_SCROLL_TRAVEL_PX
    assert plan["hearts"]["count"] == 18
    assert len(plan["hearts"]["sizes_px"]) == 18


def test_live_lyrics_plan_rejects_bad_input():
    try:
        live_lyrics_plan(["only one"]); assert False
    except ValueError:
        pass
    try:
        live_lyrics_plan(["a", "b"], step_times=[1.0, 2.0]); assert False
    except ValueError:
        pass
    try:
        live_lyrics_plan(["a", "b", "c"], step_times=[2.0, 1.0])
        assert False
    except ValueError:
        pass


def test_live_lyrics_frame_settled():
    plan = live_lyrics_plan(_LINES)
    f = live_lyrics_frame(plan, 0.0)
    assert f["active_index"] == 0
    assert f["rows"][0]["y"] == 540.0 and f["rows"][0]["opacity"] == 1.0
    assert f["rows"][0]["scale"] == 1.0 and f["rows"][0]["blur_px"] == 0.0
    assert f["rows"][1]["y"] == 690.0 and f["rows"][1]["opacity"] == 0.35
    assert f["rows"][1]["scale"] == 0.88 and f["rows"][1]["blur_px"] == 1.6
    assert f["rows"][2]["opacity"] == 0.22 and f["rows"][2]["blur_px"] == 2.7
    assert f["rows"][5]["opacity"] == 0.04 and f["rows"][5]["blur_px"] == 6.0
    f = live_lyrics_frame(plan, 2.1)  # first step + 0.5 s transition
    assert f["active_index"] == 1
    assert f["rows"][1]["y"] == 540.0 and f["rows"][1]["opacity"] == 1.0
    assert f["rows"][0]["y"] == 390.0 and f["rows"][0]["opacity"] == 0.35


def test_live_lyrics_frame_mid_transition():
    plan = live_lyrics_plan(_LINES)
    f = live_lyrics_frame(plan, 1.85)  # halfway through the 0.5 s slide
    assert f["active_index"] == 1
    assert f["rows"][0]["y"] == 465.0 and f["rows"][1]["y"] == 615.0
    assert f["rows"][0]["opacity"] == f["rows"][1]["opacity"] == 0.675
    # ease_in_out_cubic is power3.inOut: quarter-slide is 1/16 along.
    f = live_lyrics_frame(plan, 1.725)
    assert f["rows"][1]["y"] == 540.0 + (1.0 - 0.0625) * 150.0


def test_live_lyrics_word_fade():
    plan = live_lyrics_plan(_LINES)
    # Line 1 activates at 1.6 s; words sit at 45% until 1.94 s, then
    # ramp linearly to 100% by 2.16 s (power1.out).
    assert live_lyrics_frame(plan, 1.7)["rows"][1]["words"][0]["opacity"] \
        < 0.45
    mid = live_lyrics_frame(plan, 2.05)["rows"][1]["words"][0]["opacity"]
    assert abs(mid - 0.725) < 0.01
    assert live_lyrics_frame(plan, 2.16)["rows"][1]["words"][0]["opacity"] \
        == 1.0
    # Line 0 activates at t=0: its words are done fading by 0.56 s.
    assert live_lyrics_frame(plan, 0.6)["rows"][0]["words"][0]["opacity"] \
        == 1.0


def test_live_lyrics_beat_phase():
    plan = live_lyrics_plan(_LINES)
    assert live_lyrics_frame(plan, 1.6)["beat_phase"] == 0.0
    assert live_lyrics_frame(plan, 2.2)["beat_phase"] == 0.5
    assert live_lyrics_frame(plan, 2.8)["beat_phase"] == 0.0
    assert live_lyrics_frame(plan, 5.05)["beat_phase"] == 0.875


def test_live_lyrics_hearts():
    plan = live_lyrics_plan(_LINES)
    assert live_lyrics_frame(plan, 4.0)["hearts"] == []
    f = live_lyrics_frame(plan, 5.05)
    assert f["hearts_visible"] and len(f["hearts"]) == 18
    assert all(36.0 <= s <= 66.0 for s in f["hearts"])
    assert f["hearts"] == live_lyrics_frame(plan, 5.5)["hearts"]
    assert live_lyrics_frame(plan, 6.25)["hearts"] == []


def test_live_lyrics_check_clean_and_violations():
    assert live_lyrics_check(live_lyrics_plan(_LINES)) == []
    tight = live_lyrics_plan(_LINES, step_times=[1.6, 2.15, 2.7, 3.25, 3.8])
    assert any("fade" in v for v in live_lyrics_check(tight))
    overlap = live_lyrics_plan(_LINES, step_times=[1.6, 2.0, 2.4, 2.8, 3.2])
    assert any("overlap" in v for v in live_lyrics_check(overlap))
    long_line = live_lyrics_plan(["Hold on", "x" * 43])
    assert any("43 chars" in v for v in live_lyrics_check(long_line))
    short = live_lyrics_plan(_LINES)
    short["hearts"] = dict(short["hearts"], count=17)
    assert any("17 hearts" in v for v in live_lyrics_check(short))
    clipped = live_lyrics_plan(_LINES)
    clipped["duration_s"] = 7.0
    assert any("full beat" in v for v in live_lyrics_check(clipped))


def test_live_lyrics_check_settled_position():
    # A hand-built plan whose active line is not pinned at y=540.
    plan = live_lyrics_plan(_LINES)
    plan["active_y_px"] = 600.0
    assert any("y=600" in v for v in live_lyrics_check(plan))


def test_live_lyrics_ease_is_power3_in_out():
    from motion_tracks import ease_in_out_cubic
    plan = live_lyrics_plan(_LINES)
    # At u=0.25 of the slide the line has travelled 1/16 of 150 px.
    f = live_lyrics_frame(plan, 1.6 + 0.125)
    assert f["rows"][1]["y"] == 540.0 + (1.0 - ease_in_out_cubic(0.25)) * 150.0


def test_live_lyrics_scales_with_frame_height():
    plan = live_lyrics_plan(_LINES, frame_height=960)
    assert plan["active_y_px"] == 270.0 and plan["travel_px"] == 75.0
    f = live_lyrics_frame(plan, 0.0)
    assert f["rows"][0]["y"] == 270.0 and f["rows"][1]["y"] == 345.0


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
