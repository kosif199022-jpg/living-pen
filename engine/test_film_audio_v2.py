"""Tests for the film_audio v2 voice / bed / SFX / trim follow-ups.

Run: python3 -m pytest test_film_audio_v2.py
or: python3 test_film_audio_v2.py (via the shared runner below).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_audio import (
    MASTER_LUFS,
    TALKCRAFT_MASTER_LUFS,
    apply_bed_envelope,
    apply_muffled_eq,
    bed_envelope,
    check_sfx_cues,
    cuts_json,
    db_to_gain,
    diagnose_muffled,
    loudnorm_apply_command,
    loudnorm_measure_command,
    muffled_eq_recipe,
    scratch_voice_plan,
    sfx_cue_table,
    sfx_level_for_voice,
    snap_to_frame,
    snap_to_subdivision,
    subdivision_grid,
    voice_normalise_command,
    voice_normalise_params,
    voice_pre_trim,
)


def _sine(freq, n, sr, amp=0.5, phase=0.0):
    t = np.arange(n) / sr
    return amp * np.sin(2 * np.pi * freq * t + phase)


# ------------------------------------------------------- voice normalise
def test_voice_normalise_params():
    params = voice_normalise_params()
    assert params == {"standard": "ITU-R BS.1770-4",
                      "target_lkfs": -16.0,
                      "target_dbtp": -2.0,
                      "mode": "Independent"}


def test_voice_normalise_command():
    cmd = voice_normalise_command("voice.wav", "voice_norm.wav")
    joined = " ".join(cmd)
    assert "loudnorm=I=-16" in joined
    assert "TP=-2.0" in joined
    assert cmd[-1] == "voice_norm.wav"


# ------------------------------------------------------ muffled diagnosis
def test_diagnose_muffled_clean_voice():
    sr = 8000
    n = sr
    y = (_sine(200, n, sr, 0.5) + _sine(1000, n, sr, 0.3)
         + _sine(3500, n, sr, 0.15))
    res = diagnose_muffled(y, sr)
    assert res["muffled"] is False
    # 3 kHz+ band ~12 dB below the total (clean is 10-15 dB).
    assert 10.0 <= res["hf_below_db"] <= 15.0


def test_diagnose_muffled_covered_mic():
    sr = 8000
    n = sr
    y = _sine(150, n, sr, 0.5) + _sine(280, n, sr, 0.4)
    res = diagnose_muffled(y, sr)
    assert res["muffled"] is True
    assert res["hf_below_db"] > 18.0
    assert res["low_share"] > 0.9
    assert any("3 kHz+" in r for r in res["reasons"])


def test_diagnose_muffled_dual_mono():
    sr = 8000
    n = sr
    sig = _sine(440, n, sr, 0.5)
    y = np.column_stack([sig, sig])
    res = diagnose_muffled(y, sr)
    assert res["dual_mono"] is True
    assert res["two_mic_suspect"] is not True


def test_diagnose_muffled_two_mic_sum():
    sr = 8000
    n = sr
    left = _sine(440, n, sr, 0.5)
    right = _sine(440, n, sr, 0.4, phase=0.7)
    y = np.column_stack([left, right])
    res = diagnose_muffled(y, sr)
    assert res["dual_mono"] is False
    assert res["two_mic_suspect"] is True
    assert any("two-mic" in r for r in res["reasons"])


def test_muffled_eq_recipe_values():
    recipe = muffled_eq_recipe()
    assert recipe["highpass_hz"] == 80
    assert recipe["low_cut"] == {"freq_hz": 250, "gain_db": -3, "q": 1.2}
    assert recipe["presence"] == {"freq_hz": 3500, "gain_db": 3, "q": 1.0}
    assert recipe["air_shelf"] == {"freq_hz": 10000, "gain_db": 2}


def _band_ratio(before, after, sr, freq, half_width=0.1):
    def band(y):
        spec = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
        freqs = np.fft.rfftfreq(len(y), d=1.0 / sr)
        mask = (freqs >= freq * (1 - half_width)) & \
            (freqs <= freq * (1 + half_width))
        return float(np.sum(spec[mask]))
    return band(after) / band(before)


def test_apply_muffled_eq_band_moves():
    sr = 44100
    n = sr
    y = (_sine(250, n, sr, 0.5) + _sine(3500, n, sr, 0.5)
         + _sine(15000, n, sr, 0.5))
    out = apply_muffled_eq(y, sr)
    assert len(out) == n
    assert np.all(np.isfinite(out))
    # 250 Hz cut, 3.5 kHz boost, 10 kHz+ shelf boost.
    assert _band_ratio(y, out, sr, 250) < 1.0
    assert _band_ratio(y, out, sr, 3500) > 1.2
    assert _band_ratio(y, out, sr, 15000) > 1.1


def test_apply_muffled_eq_deterministic():
    sr = 8000
    y = _sine(440, sr, sr)
    assert np.array_equal(apply_muffled_eq(y, sr),
                          apply_muffled_eq(y, sr))


# --------------------------------------------------------- music-bed bed
def test_bed_envelope_levels():
    sr = 100
    env = bed_envelope([(0.0, 2.0), (5.0, 8.0)], [(2.0, 5.0)],
                       duration_s=8.0, sr=sr)
    assert len(env) == 800
    assert abs(env[50] - db_to_gain(-14.0)) < 1e-9   # speech: -14 dB
    assert env[350] == 1.0                          # mid B-roll: full
    assert 0.3 < env[150] < 0.7                     # mid-rise
    assert env[490] < 0.4                           # falling to speech
    assert env[-1] == db_to_gain(-14.0)             # back under speech


def test_apply_bed_envelope():
    bed = np.ones(100)
    env = np.full(100, 0.5)
    out = apply_bed_envelope(bed, env)
    assert np.allclose(out, 0.5)


# -------------------------------------------------------------- SFX cues
def test_sfx_cue_table_clean():
    cues = [{"t": 1.0, "name": "whoosh", "vol": 0.3},
            {"t": 2.0, "name": "thud", "vol": 0.2}]
    res = sfx_cue_table(cues, fps=30)
    assert res["violations"] == []
    assert len(res["cues"]) == 2


def test_sfx_cue_table_too_loud_and_too_dense():
    cues = [{"t": 1.0, "name": "whoosh", "vol": 0.3},
            {"t": 1.01, "name": "thud", "vol": 0.3},
            {"t": 2.0, "name": "ding", "vol": 0.5}]
    violations = check_sfx_cues(cues, fps=30)
    rules = [v["rule"] for v in violations]
    assert rules.count("sfx_too_dense") == 1
    assert rules.count("sfx_too_loud") == 1
    assert sfx_cue_table(cues, fps=30)["cues"][2]["vol"] == 0.5


def test_sfx_level_for_voice():
    assert sfx_level_for_voice(-12.0) == -24.0


# ------------------------------------------------------- pre-trim + EDL
def test_snap_to_frame():
    assert snap_to_frame(1.234, fps=30) == round(1.234 * 30) / 30
    assert snap_to_frame(1.0, fps=30) == 1.0


def test_voice_pre_trim_plan():
    plan = voice_pre_trim(10.0, remove_ranges=[(2.0, 2.5)],
                          long_pauses=[(5.0, 6.0)])
    kept = plan["kept"]
    # Kept times are rounded to 4 decimals; 0.25 s is not on the
    # 30 fps grid, so the head snaps to 8/30 s.
    head = round(snap_to_frame(0.25, 30), 4)
    assert kept[0] == (head, 2.0, 0.0)
    # Long pause 5.0-6.0 s compressed to 0.35 s (frame-snapped).
    assert kept[1][0] == 2.5
    assert abs(kept[1][1] - 5.35) < 1.0 / 30.0
    assert abs(kept[1][2] - (2.0 - head)) < 1e-9
    assert kept[2][0] == 6.0
    assert kept[2][1] == 9.5  # tail 0.5 s trimmed
    assert abs(plan["new_duration"] - 8.07) < 0.02
    assert plan["removed_s"] > 1.0


def test_voice_pre_trim_short_pause_kept():
    plan = voice_pre_trim(5.0, long_pauses=[(2.0, 2.5)])  # 0.5 s < 0.7 s
    head = round(snap_to_frame(0.25, 30), 4)
    assert plan["kept"] == [(head, 4.5, 0.0)]
    assert plan["new_duration"] == round(4.5 - head, 4)


def test_cuts_json_edl():
    plan = voice_pre_trim(10.0, remove_ranges=[(2.0, 2.5)],
                          long_pauses=[(5.0, 6.0)])
    edl = cuts_json(plan)
    assert edl["format"] == "cuts.json"
    assert len(edl["cuts"]) == 3
    assert edl["cuts"][0] == {
        "source_start": round(snap_to_frame(0.25, 30), 4),
        "source_end": 2.0, "new_start": 0.0}
    assert edl["new_duration"] == plan["new_duration"]


# --------------------------------------------------- scratch voice first
def test_scratch_voice_plan():
    plan = scratch_voice_plan(["Hello world",
                               "This is a test of the voice"])
    assert plan["sentences"][0]["words"] == 2
    assert plan["sentences"][0]["duration_s"] == 0.8   # 2 words @ 2.5 w/s
    assert plan["sentences"][1]["start_s"] == 1.1      # 0.8 + 0.3 gap
    assert plan["sentences"][1]["words"] == 7
    assert plan["total_s"] == 3.9
    assert plan["wpm"] == 150.0


# ------------------------------------------------------------ loudnorm
def test_loudnorm_measure_command():
    cmd = loudnorm_measure_command("mix.wav")
    joined = " ".join(cmd)
    assert "loudnorm=I=-14.0:TP=-1.5:LRA=11:print_format=json" in joined
    assert cmd[-2:] == ["null", "-"]


def test_loudnorm_apply_command_master():
    measured = {"input_i": -18.2, "input_tp": -3.1, "input_lra": 9.5,
                "input_thresh": -34.0, "target_offset": 0.4}
    cmd = loudnorm_apply_command("mix.wav", "master.wav", measured)
    joined = " ".join(cmd)
    assert "linear=true" in joined
    assert "I=-14" in joined
    assert "-ar" in cmd and "48000" in cmd
    assert "-c:a" in cmd and "aac" in cmd
    assert "measured_I=-18.2" in joined
    assert cmd[-1] == "master.wav"


def test_loudnorm_apply_command_talkcraft_variant():
    measured = {"input_i": -18.2, "input_tp": -3.1, "input_lra": 9.5,
                "input_thresh": -34.0, "target_offset": 0.4}
    assert MASTER_LUFS == -14.0
    assert TALKCRAFT_MASTER_LUFS == -15.0
    cmd = loudnorm_apply_command("mix.wav", "master.wav", measured,
                                 target_lufs=TALKCRAFT_MASTER_LUFS)
    assert "I=-15" in " ".join(cmd)


def test_loudnorm_apply_command_missing_measured():
    try:
        loudnorm_apply_command("mix.wav", "master.wav", {"input_i": -18.0})
    except ValueError as exc:
        assert "measured" in str(exc)
        return
    raise AssertionError("missing measured values accepted")


# ------------------------------------------------- subdivision grid
def test_subdivision_grid_sixteenths():
    # 120 BPM: beat = 0.5 s, 16th = 0.125 s.
    grid = subdivision_grid(120.0, 1.0, per_beat=4)
    assert grid == [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875]
    assert subdivision_grid(120.0, 1.0, per_beat=2) == [0.0, 0.25, 0.5, 0.75]
    assert subdivision_grid(120.0, 1.0, offset=0.1, per_beat=4)[0] == 0.1


def test_snap_to_subdivision():
    assert snap_to_subdivision(0.30, 120.0, per_beat=4) == 0.25
    assert snap_to_subdivision(0.32, 120.0, per_beat=4) == 0.375
    assert snap_to_subdivision(-1.0, 120.0, per_beat=4) == 0.0
    assert snap_to_subdivision(0.5, 120.0, per_beat=4) == 0.5


def test_subdivision_bad_inputs_raise():
    for fn in (lambda: subdivision_grid(0, 1.0),
               lambda: subdivision_grid(120.0, 1.0, per_beat=0),
               lambda: snap_to_subdivision(0.1, -120.0)):
        try:
            fn()
        except ValueError:
            continue
        raise AssertionError("bad input accepted")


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
