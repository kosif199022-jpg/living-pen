"""Tests for film_export YouTube / formats / loudness (v2 additions).

Run: python3 -m pytest test_film_export_v2.py
or: python3 test_film_export_v2.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_export import (  # noqa: E402
    LOUDNORM_LRA, LOUDNORM_TP, MASTER_LUFS, NARRATION_LUFS,
    ONE_PIECE_MANY_FORMATS, QUIET_MIX_LUFS, YOUTUBE_H264, YOUTUBE_H265,
    delivery_loudnorm_command, export_preset, loudnorm_apply_filter,
    loudnorm_measure_filter, reframe_plan, youtube_export_command,
)

_MEASURED = {"measured_I": -18.5, "measured_TP": -3.2,
             "measured_LRA": 8.0, "measured_thresh": -30.0,
             "offset": 0.5}


def test_youtube_h264_preset_values():
    assert YOUTUBE_H264["vcodec"] == "libx264"
    assert YOUTUBE_H264["bitrate"] == "50M"
    assert YOUTUBE_H264["color_tag"] == "Rec.709-A"
    assert YOUTUBE_H264["color_primaries"] == "bt709"
    assert YOUTUBE_H264["color_trc"] == "bt709"
    assert YOUTUBE_H264["colorspace"] == "bt709"
    assert YOUTUBE_H264["acodec"] == "aac"
    assert YOUTUBE_H264["audio_bitrate"] == "320k"
    assert YOUTUBE_H264["audio_rate"] == 48000


def test_youtube_h265_preset_values():
    assert YOUTUBE_H265["vcodec"] == "libx265"
    assert YOUTUBE_H265["bitrate"] == "30M"
    assert YOUTUBE_H265["color_tag"] == "Rec.709-A"
    assert YOUTUBE_H265["audio_bitrate"] == "320k"
    assert YOUTUBE_H265["audio_rate"] == 48000


def test_youtube_export_command_h264():
    cmd = youtube_export_command("in.mp4", "out.mp4", codec="h264",
                                 audio_path="mix.wav")
    assert cmd[:3] == ["ffmpeg", "-y", "-i"]
    assert "libx264" in cmd and "50M" in cmd
    assert "bt709" in cmd and "320k" in cmd and "48000" in cmd
    assert cmd[-1] == "out.mp4"


def test_youtube_export_command_video_only():
    cmd = youtube_export_command("in.mp4", "out.mp4", codec="h264")
    assert "libx264" in cmd and "50M" in cmd and "bt709" in cmd
    assert "320k" not in cmd  # no audio mapped without an audio path


def test_youtube_export_command_h265_with_audio():
    cmd = youtube_export_command("in.mp4", "out.mp4", codec="h265",
                                 audio_path="mix.wav")
    assert "libx265" in cmd and "30M" in cmd
    assert "mix.wav" in cmd and "aac" in cmd


def test_youtube_export_command_bad_codec_raises():
    try:
        youtube_export_command("in.mp4", "out.mp4", codec="vp9")
    except ValueError:
        return
    raise AssertionError("bad codec accepted")


def test_export_preset_youtube():
    preset = export_preset("youtube")
    assert preset["bitrate"] == "50M"
    assert export_preset("youtube-h265")["bitrate"] == "30M"


def test_one_piece_many_formats():
    assert ONE_PIECE_MANY_FORMATS == ("9:16", "1:1", "4:5", "16:9")


def test_reframe_plan_never_cropped_vertical_master():
    plan = reframe_plan(1080, 1920)
    assert plan["9:16"] == {"canvas": (1080, 1920),
                            "content": (1080, 1920), "pad": (0, 0),
                            "scale": 1.0}
    assert plan["1:1"]["canvas"] == (1080, 1080)
    assert plan["1:1"]["content"] == (606, 1080)
    assert plan["1:1"]["pad"] == (237, 0)
    assert plan["4:5"]["canvas"] == (1080, 1350)
    assert plan["4:5"]["content"] == (758, 1350)
    assert plan["16:9"]["canvas"] == (1920, 1080)
    assert plan["16:9"]["content"] == (606, 1080)
    # Content always fits inside its canvas (never cropped).
    for name, entry in plan.items():
        cw, ch = entry["canvas"]
        pw, ph = entry["content"]
        assert pw <= cw and ph <= ch
        assert entry["scale"] <= 1.0


def test_reframe_plan_widescreen_master():
    plan = reframe_plan(1920, 1080)
    assert plan["16:9"]["content"] == (1920, 1080)
    assert plan["16:9"]["scale"] == 1.0
    assert plan["9:16"]["content"] == (1080, 606)
    assert plan["9:16"]["pad"] == (0, 657)


def test_loudness_constants():
    assert MASTER_LUFS == -14.0
    assert QUIET_MIX_LUFS == -18.0
    assert NARRATION_LUFS == -15.0
    assert LOUDNORM_TP == -1.5
    assert LOUDNORM_LRA == 11.0


def test_loudnorm_measure_filter():
    filt = loudnorm_measure_filter()
    assert filt == ("loudnorm=I=-14.0:TP=-1.5:LRA=11.0"
                    ":print_format=json")
    assert loudnorm_measure_filter(-15.0).startswith("loudnorm=I=-15.0:")


def test_loudnorm_apply_filter():
    filt = loudnorm_apply_filter(_MEASURED)
    assert filt.startswith("loudnorm=I=-14.0:TP=-1.5:LRA=11.0")
    assert "measured_I=-18.50" in filt
    assert "measured_TP=-3.20" in filt
    assert "measured_LRA=8.00" in filt
    assert "measured_thresh=-30.00" in filt
    assert "offset=0.50" in filt
    assert filt.endswith(":linear=true")


def test_loudnorm_apply_filter_missing_measured_raises():
    try:
        loudnorm_apply_filter({"measured_I": -18.5})
    except ValueError:
        return
    raise AssertionError("incomplete measured loudnorm accepted")


def test_delivery_loudnorm_command():
    cmd = delivery_loudnorm_command("in.wav", "out.m4a", _MEASURED)
    assert cmd[:3] == ["ffmpeg", "-y", "-i"]
    assert "-ar" in cmd and "48000" in cmd
    assert "loudnorm" in " ".join(cmd)
    assert cmd[-1] == "out.m4a"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
