"""Tests for film_export YouTube / formats / loudness (v2 additions).

Run: python3 -m pytest test_film_export_v2.py
or: python3 test_film_export_v2.py
"""
import hashlib
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_export import (  # noqa: E402
    LOUDNORM_LRA, LOUDNORM_TP, MASTER_LUFS, NARRATION_LUFS,
    ONE_PIECE_MANY_FORMATS, QUIET_MIX_LUFS, YOUTUBE_H264, YOUTUBE_H265,
    delivery_loudnorm_command, export_preset, ffprobe_info,
    frames_to_mp4, loudnorm_apply_filter, loudnorm_measure_filter,
    reframe_plan, verify_loop, youtube_export_command,
)
from film_check import loop_plan, loopcheck  # noqa: E402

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


def _stable_preset():
    return {"width": 64, "height": 96, "fps": 24,
            "vcodec": "libx264", "pix_fmt": "yuv420p", "crf": 20,
            "acodec": "aac", "audio_bitrate": "192k"}


def _stable_frames(n=6, w=64, h=96):
    out = []
    for i in range(n):
        f = np.zeros((h, w, 3), dtype=np.uint8)
        f[:, :, 1] = 100 + i * 10
        f[10 + i * 5:30 + i * 5, 10:40] = (255, 220, 120)
        out.append(f)
    return out


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def test_all_video_encodes_are_single_threaded():
    """Every video encode in film_export is single-threaded.

    libx264/libx265 threaded lookahead / rate control varies with
    thread scheduling on a shared-CPU machine, so a multi-threaded
    encode of identical frames can land on different bytes run to
    run -- caught in film_pipeline.py 2026-12-07, when the
    turntable double-render hash failed about 1 time in 3 while
    every frame hash stayed identical. This scan pins the flag at
    every encode site in this module so a future export cannot
    reintroduce the flake.
    """
    import re

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "film_export.py")
    src = open(path, encoding="utf-8").read()
    sites = [m.start() for m in re.finditer(r'"-c:v"', src)]
    assert len(sites) >= 2, "expected at least 2 video encode sites"
    for pos in sites:
        window = src[pos:pos + 120]
        assert '"-threads", "1"' in window, (
            "video encode without -threads 1 near offset %d" % pos)


def test_youtube_export_command_is_single_threaded():
    for codec in ("h264", "h265"):
        cmd = youtube_export_command("in.mp4", "out.mp4", codec=codec,
                                     audio_path="mix.wav")
        assert "-threads" in cmd, codec
        assert cmd[cmd.index("-threads") + 1] == "1", codec


def test_frames_to_mp4_bytes_are_stable():
    """Two encodes of the same frames land on identical bytes."""
    with tempfile.TemporaryDirectory() as d:
        hashes = []
        for name in ("a.mp4", "b.mp4", "c.mp4", "d.mp4"):
            path = os.path.join(d, name)
            frames_to_mp4(_stable_frames(), path, _stable_preset())
            hashes.append(_sha256(path))
        assert hashes[0] == hashes[1] == hashes[2] == hashes[3], hashes


def test_ffprobe_info_reports_audio_layout_and_colour():
    """ffprobe_info now measures colour + audio layout + stream times."""
    import math
    import struct
    import wave

    from film_export import ffprobe_info
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "tone.wav")
        with wave.open(wav, "wb") as fh:
            fh.setnchannels(2)
            fh.setsampwidth(2)
            fh.setframerate(48000)
            frames = b"".join(
                struct.pack("<hh", int(8000 * math.sin(
                    2.0 * math.pi * 440.0 * i / 48000)),
                    int(8000 * math.sin(
                        2.0 * math.pi * 440.0 * i / 48000)))
                for i in range(48000))
            fh.writeframes(frames)
        info = ffprobe_info(wav)
        assert info["has_audio"] is True
        assert info["audio_codec"] == "pcm_s16le"
        assert info["sample_rate_hz"] == 48000
        assert info["channels"] == 2
        assert abs(info["duration_s"] - 1.0) < 0.02, info
        assert abs((info["audio_duration_s"] or 0) - 1.0) < 0.02
        assert info["stream_count"] == 1
        mp4 = os.path.join(d, "clip.mp4")
        frames_to_mp4(_stable_frames(), mp4, _stable_preset())
        clip = ffprobe_info(mp4)
        assert clip["has_audio"] is False
        assert clip["video_codec"] == "h264"
        assert clip["stream_count"] == 1
        assert clip["video_duration_s"] is not None
        assert "color_space" in clip and "bitrate_kbps" in clip
        assert clip["size_bytes"] and clip["size_bytes"] > 0
        try:
            ffprobe_info(os.path.join(d, "missing.mp4"))
        except RuntimeError:
            pass
        else:
            raise AssertionError("missing file probed without error")


def _loop_frames(positions, w=64, h=96):
    """Tiny RGB frames: a bright bar at x=positions[i]."""
    frames = []
    for x in positions:
        f = np.zeros((h, w, 3), dtype=np.uint8)
        f[20:60, int(x):int(x) + 8, :] = 255
        frames.append(f)
    return frames


def test_verify_loop_hold_pass_and_fail():
    plan = loop_plan("hold", 0.5, fps=24, hold_frames=2)
    good = _loop_frames([0, 8, 16, 24, 32, 40, 32, 24, 16, 8, 0, 0])
    assert verify_loop(good, plan)["pass"] is True
    bad = _loop_frames([0, 8, 16, 24, 32, 40, 32, 24, 16, 8, 0, 8])
    r = verify_loop(bad, plan)
    assert r["pass"] is False and r["failures"]
    assert loopcheck(good, plan)["pass"] is True  # same verdict, no import


def test_frames_to_mp4_loop_gate_encodes_good_refuses_bad():
    plan = loop_plan("hold", 0.5, fps=24, hold_frames=2)
    good = _loop_frames([0, 8, 16, 24, 32, 40, 32, 24, 16, 8, 0, 0])
    bad = _loop_frames([0, 8, 16, 24, 32, 40, 32, 24, 16, 8, 0, 8])
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "loop.mp4")
        frames_to_mp4(good, out, _stable_preset(), loop=plan)
        assert os.path.exists(out) and os.path.getsize(out) > 0
        refused = os.path.join(d, "refused.mp4")
        try:
            frames_to_mp4(bad, refused, _stable_preset(), loop=plan)
            raise AssertionError("bad loop encoded without refusal")
        except ValueError as e:
            assert "loop check failed" in str(e)
        assert not os.path.exists(refused)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
