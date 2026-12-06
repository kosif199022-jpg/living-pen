"""Tests for the beat_sync v2 transcript-cut / voice-clock follow-ups.

Run: python3 -m pytest test_beat_sync_v2.py
or: python3 test_beat_sync_v2.py (via the shared runner below).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from beat_sync import (
    align_to_bar_line,
    bgm_section_alignment,
    check_shot_timing,
    check_words_per_second,
    cut_beat_error,
    flag_off_beat_cuts,
    pause_settings,
    scene_edges,
    sentence_beats,
    shorten_pause,
    silence_map,
    split_air,
    voice_clock_beat,
    word_edges,
)


def _signal_with_gap(sr=8000):
    """2 s: tone 0-0.5 s, silence 0.5-1.0 s, tone 1.0-2.0 s."""
    t = np.arange(2 * sr) / sr
    y = 0.5 * np.sin(2 * np.pi * 440.0 * t)
    y[int(0.5 * sr):int(1.0 * sr)] = 0.0
    return y, sr


def test_silence_map_finds_gap():
    y, sr = _signal_with_gap()
    spans = silence_map(y, sr)
    assert len(spans) == 1
    start, end = spans[0]
    assert abs(start - 0.5) <= 0.02
    assert abs(end - 1.0) <= 0.02


def test_silence_map_short_gap_ignored():
    sr = 8000
    t = np.arange(2 * sr) / sr
    y = 0.5 * np.sin(2 * np.pi * 440.0 * t)
    y[int(0.5 * sr):int(0.6 * sr)] = 0.0  # 0.1 s < 0.25 s minimum
    assert silence_map(y, sr) == []


def test_silence_map_empty():
    assert silence_map(np.array([]), 8000) == []


def test_word_edges():
    assert word_edges(1.0, 1.5) == (0.92, 1.62)


def test_scene_edges():
    assert scene_edges(1.0, 5.0) == (0.5, 5.6)


def test_pause_settings():
    assert pause_settings("class") == {"max_pause": 0.5, "pause_keep": 0.3}
    assert pause_settings("vlog") == {"max_pause": 1.0, "pause_keep": 0.6}


def test_shorten_pause():
    assert shorten_pause(0.8, "vlog") == 0.8   # under the vlog max
    assert shorten_pause(1.5, "vlog") == 0.6   # over -> keep 0.6
    assert shorten_pause(0.8, "class") == 0.3  # over the class max
    assert shorten_pause(0.4, "class") == 0.4


def test_split_air():
    assert split_air(1.0) == (0.4, 0.6)
    before, after = split_air(2.5)
    assert before + after == 2.5


def test_voice_clock_beat():
    assert voice_clock_beat(5.0) == 5.3


def test_sentence_beats():
    assert sentence_beats([(0.0, 1.0), (1.3, 2.5)]) == [1.3, 2.8]


def test_check_words_per_second():
    res = check_words_per_second(7, 2.0)
    assert res == {"words_per_second": 3.5, "ok": True}
    assert check_words_per_second(8, 2.0)["ok"] is False
    assert check_words_per_second(8, 2.0)["words_per_second"] == 4.0


def test_check_shot_timing_all_ok():
    res = check_shot_timing(0.0, 4.0, [1.0, 3.0],
                            [(1.0, 1.0), (3.0, 3.0)])
    assert all(r["ok"] for r in res)
    assert [r["check"] for r in res] == [
        "empty_stage", "nothing_before_word_anchor", "shot_tail",
        "nothing_before_word_anchor", "shot_tail"]


def test_check_shot_timing_empty_stage():
    res = check_shot_timing(0.0, 4.0, [2.0], [(2.0, 2.0)])
    empty = [r for r in res if r["check"] == "empty_stage"][0]
    assert empty["ok"] is False
    assert empty["level"] == "fail"


def test_check_shot_timing_no_motion_anchor():
    res = check_shot_timing(0.0, 4.0, [1.0], [])
    assert res[0]["check"] == "empty_stage"
    assert res[0]["ok"] is False


def test_check_shot_timing_nothing_before_word_anchor():
    res = check_shot_timing(0.0, 4.0, [1.0], [(0.9, 1.0)])
    bad = [r for r in res
           if r["check"] == "nothing_before_word_anchor"][0]
    assert bad["ok"] is False
    assert bad["level"] == "fail"


def test_check_shot_timing_shot_tail():
    res = check_shot_timing(0.0, 4.0, [3.8], [(3.8, 3.8)])
    tail = [r for r in res if r["check"] == "shot_tail"][0]
    assert tail["ok"] is False
    assert tail["level"] == "fail"
    res = check_shot_timing(0.0, 4.0, [3.4], [(3.4, 3.4)])
    tail = [r for r in res if r["check"] == "shot_tail"][0]
    assert tail["ok"] is True
    assert tail["level"] == "warn"  # 0.6 s: inside the 0.7 s warn band


def test_cut_beat_error():
    beats = [0.5, 1.0, 1.5]
    err = cut_beat_error(1.02, beats)
    assert err["nearest_beat"] == 1.0
    assert err["error_s"] == 0.02
    assert err["error_frames_30fps"] == 0.6
    assert cut_beat_error(1.02, []) is None


def test_flag_off_beat_cuts():
    beats = [0.5, 1.0, 1.5, 2.0]
    flagged = flag_off_beat_cuts([1.02, 1.6], beats)
    assert len(flagged) == 1
    assert flagged[0]["cut"] == 1.6
    assert abs(flagged[0]["error_s"] - 0.1) < 1e-9
    assert flag_off_beat_cuts([1.02], beats) == []


def test_align_to_bar_line():
    res = align_to_bar_line(5.1, bpm=120.0)
    assert res["bar_line"] == 6.0
    assert res["offset_s"] == -0.9
    res = align_to_bar_line(2.05, bpm=120.0)
    assert res["bar_line"] == 2.0
    assert res["offset_s"] == 0.05


def test_bgm_section_alignment():
    res = bgm_section_alignment(120.0, [0.1, 2.1, 4.2])
    assert [r["bar_line"] for r in res] == [0.0, 2.0, 4.0]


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
