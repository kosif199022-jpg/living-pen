"""Living Pen — film_export: ffmpeg export and ffprobe verification.

Delivery formats (free tools only — ffmpeg + ffprobe):

- ``VERTICAL_9_16`` — 1080x1920, 24 fps, H.264 yuv420p + AAC, faststart
  (the reel / Shorts format).
- ``WIDESCREEN_16_9`` — 1920x1080, 24 fps, same codecs.

Frames are piped to ffmpeg as raw RGB video (no intermediate image
files needed), audio is muxed in a second pass when given, and the
result is verified with ``ffprobe``: resolution, fps, duration,
codecs and audio presence are read back from the file itself — the
export is only reported as done when ffprobe confirms it.
"""

from __future__ import annotations

import json
import os
import subprocess

import numpy as np

__all__ = [
    "VERTICAL_9_16",
    "WIDESCREEN_16_9",
    "export_preset",
    "frames_to_mp4",
    "mux_audio",
    "ffprobe_info",
    "verify_output",
    "ffmpeg_available",
    # YouTube delivery + one-piece-many-formats + loudness
    # (open-video-edit-skills / video-talkcraft studies).
    "YOUTUBE_H264",
    "YOUTUBE_H265",
    "ONE_PIECE_MANY_FORMATS",
    "MASTER_LUFS",
    "QUIET_MIX_LUFS",
    "NARRATION_LUFS",
    "LOUDNORM_TP",
    "LOUDNORM_LRA",
    "youtube_export_command",
    "reframe_plan",
    "loudnorm_measure_filter",
    "loudnorm_apply_filter",
    "delivery_loudnorm_command",
    # Loop verification (motion-launch-videos loopcheck model):
    # a looping reel is checked before it is encoded.
    "verify_loop",
]

VERTICAL_9_16 = {"width": 1080, "height": 1920, "fps": 24,
                 "vcodec": "libx264", "pix_fmt": "yuv420p",
                 "crf": 20, "acodec": "aac", "audio_bitrate": "192k"}
WIDESCREEN_16_9 = {"width": 1920, "height": 1080, "fps": 24,
                   "vcodec": "libx264", "pix_fmt": "yuv420p",
                   "crf": 20, "acodec": "aac", "audio_bitrate": "192k"}
_PRESETS = {"9:16": VERTICAL_9_16, "16:9": WIDESCREEN_16_9,
            "vertical": VERTICAL_9_16, "widescreen": WIDESCREEN_16_9}


# ---------------------------------------------------------------------------
# YouTube delivery, one-piece-many-formats, loudness.
#
# YouTube export (open-video-edit-skills study): H.264 at 50 Mb/s or
# H.265 at 30 Mb/s, Rec.709-A colour, AAC 320 kb/s at 48 kHz.
# One master, many formats: 9:16 / 1:1 / 4:5 / 16:9 from the same
# piece, scaled to fit — never cropped.
# Loudness: -14 LUFS master (the -14 family, 11th confirmation);
# -18 LUFS is the quiet-mix variant (music under voice); the
# narration-film delivery number -15 LUFS is kept as a named variant.
# ---------------------------------------------------------------------------

# YouTube export presets (Rec.709-A colour tags on both).
YOUTUBE_H264 = {"width": 1920, "height": 1080, "fps": 30,
                "vcodec": "libx264", "pix_fmt": "yuv420p",
                "bitrate": "50M", "color_tag": "Rec.709-A",
                "color_primaries": "bt709", "color_trc": "bt709",
                "colorspace": "bt709", "acodec": "aac",
                "audio_bitrate": "320k", "audio_rate": 48000}
YOUTUBE_H265 = {"width": 1920, "height": 1080, "fps": 30,
                "vcodec": "libx265", "pix_fmt": "yuv420p",
                "bitrate": "30M", "color_tag": "Rec.709-A",
                "color_primaries": "bt709", "color_trc": "bt709",
                "colorspace": "bt709", "acodec": "aac",
                "audio_bitrate": "320k", "audio_rate": 48000}
_PRESETS["youtube"] = YOUTUBE_H264
_PRESETS["youtube-h264"] = YOUTUBE_H264
_PRESETS["youtube-h265"] = YOUTUBE_H265

# One piece, many formats — every format the master is delivered in.
ONE_PIECE_MANY_FORMATS = ("9:16", "1:1", "4:5", "16:9")
_FORMAT_CANVAS = {"9:16": (1080, 1920), "1:1": (1080, 1080),
                  "4:5": (1080, 1350), "16:9": (1920, 1080)}

# Loudness targets (LUFS): master -14, quiet mix -18, narration -15.
MASTER_LUFS = -14.0
QUIET_MIX_LUFS = -18.0
NARRATION_LUFS = -15.0
LOUDNORM_TP = -1.5
LOUDNORM_LRA = 11.0


def youtube_export_command(input_path, output_path, codec="h264",
                           audio_path=None):
    """ffmpeg command for a YouTube export (does not run it).

    ``codec`` is ``"h264"`` (50 Mb/s) or ``"h265"`` (30 Mb/s); both
    carry Rec.709-A colour tags and AAC 320 kb/s at 48 kHz. Returns
    the argument list.
    """
    preset = YOUTUBE_H264 if codec == "h264" else None
    if preset is None and codec == "h265":
        preset = YOUTUBE_H265
    if preset is None:
        raise ValueError("codec must be 'h264' or 'h265'")
    cmd = ["ffmpeg", "-y", "-i", str(input_path)]
    if audio_path:
        cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0"]
    cmd += ["-c:v", preset["vcodec"], "-b:v", preset["bitrate"],
            "-threads", "1",
            "-pix_fmt", preset["pix_fmt"],
            "-color_primaries", preset["color_primaries"],
            "-color_trc", preset["color_trc"],
            "-colorspace", preset["colorspace"],
            "-r", str(preset["fps"])]
    if audio_path:
        cmd += ["-c:a", preset["acodec"], "-b:a",
                preset["audio_bitrate"], "-ar",
                str(preset["audio_rate"])]
    cmd += ["-movflags", "+faststart", str(output_path)]
    return cmd


def reframe_plan(master_w, master_h):
    """One-piece-many-formats reframe plan: scale to fit, never crop.

    For each of 9:16 / 1:1 / 4:5 / 16:9, returns ``{"canvas",
    "content", "pad", "scale"}`` — the target canvas size, the
    content size after scaling the master to fit inside it, the
    (pad_x, pad_y) centring offsets, and the scale factor (<= 1, the
    master is never upscaled). The full master frame always fits;
    the leftover space is padding, never a crop.
    """
    mw, mh = int(master_w), int(master_h)
    if mw <= 0 or mh <= 0:
        raise ValueError("master size must be positive")
    plan = {}
    for name in ONE_PIECE_MANY_FORMATS:
        cw, ch = _FORMAT_CANVAS[name]
        scale = min(cw / mw, ch / mh, 1.0)
        # Even dimensions (H.264 yuv420p needs them).
        content_w = int(mw * scale) // 2 * 2
        content_h = int(mh * scale) // 2 * 2
        plan[name] = {"canvas": (cw, ch),
                      "content": (content_w, content_h),
                      "pad": ((cw - content_w) // 2,
                              (ch - content_h) // 2),
                      "scale": round(scale, 6)}
    return plan


def loudnorm_measure_filter(target_lufs=MASTER_LUFS):
    """First pass of two-pass loudnorm: the measure filter string.

    ``loudnorm=I=<target>:TP=-1.5:LRA=11:print_format=json`` — the
    measure pass prints the measured values; the apply pass uses
    them. One pass is dynamic mode and crushes SFX transients, so
    delivery always uses two passes.
    """
    return ("loudnorm=I=%.1f:TP=%.1f:LRA=%.1f:print_format=json"
            % (float(target_lufs), LOUDNORM_TP, LOUDNORM_LRA))


def loudnorm_apply_filter(measured, target_lufs=MASTER_LUFS):
    """Second pass of two-pass loudnorm: the linear apply filter.

    ``measured`` is the dict from the measure pass (``measured_I``,
    ``measured_TP``, ``measured_LRA``, ``measured_thresh``,
    ``offset``). Returns the filter string with ``linear=true``.
    """
    for key in ("measured_I", "measured_TP", "measured_LRA",
                "measured_thresh", "offset"):
        if key not in measured:
            raise ValueError("measured loudnorm is missing %r" % key)
    return ("loudnorm=I=%.1f:TP=%.1f:LRA=%.1f"
            ":measured_I=%.2f:measured_TP=%.2f:measured_LRA=%.2f"
            ":measured_thresh=%.2f:offset=%.2f:linear=true"
            % (float(target_lufs), LOUDNORM_TP, LOUDNORM_LRA,
               float(measured["measured_I"]),
               float(measured["measured_TP"]),
               float(measured["measured_LRA"]),
               float(measured["measured_thresh"]),
               float(measured["offset"])))


def delivery_loudnorm_command(input_path, output_path, measured,
                              target_lufs=MASTER_LUFS):
    """ffmpeg command for the delivery loudnorm pass (does not run it).

    Applies the two-pass loudnorm filter and resamples to 48 kHz
    (loudnorm upsamples internally to 192 kHz, so without ``-ar``
    96 kHz leaks into the AAC).
    """
    filt = loudnorm_apply_filter(measured, target_lufs)
    return ["ffmpeg", "-y", "-i", str(input_path),
            "-af", filt, "-ar", "48000",
            "-c:a", "aac", "-b:a", "192k", str(output_path)]


def ffmpeg_available():
    """True when ffmpeg and ffprobe are on PATH."""
    import shutil
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def export_preset(name="9:16"):
    """A copy of a named preset dict (``9:16`` or ``16:9``)."""
    if name not in _PRESETS:
        raise ValueError(f"unknown preset: {name!r}")
    return dict(_PRESETS[name])


def _ffmpeg_video_cmd(output_path, preset, audio_path=None):
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{preset['width']}x{preset['height']}",
           "-r", str(preset["fps"]), "-i", "-"]
    if audio_path:
        cmd += ["-i", str(audio_path)]
    cmd += ["-map", "0:v:0"]
    if audio_path:
        cmd += ["-map", "1:a:0"]
    # "-threads 1": libx264/libx265 threaded lookahead and rate
    # control vary with thread scheduling on a shared-CPU machine,
    # so a multi-threaded encode of identical frames can land on
    # different bytes run to run (caught in film_pipeline.py
    # 2026-12-07: the turntable double-render hash failed about
    # 1 time in 3 while every frame hash stayed identical). One
    # thread makes identical frames land on identical bytes.
    cmd += ["-c:v", preset["vcodec"], "-threads", "1",
            "-pix_fmt", preset["pix_fmt"]]
    if "bitrate" in preset:  # YouTube presets: fixed bitrate, no CRF
        cmd += ["-b:v", preset["bitrate"]]
    else:
        cmd += ["-crf", str(preset["crf"])]
    cmd += ["-r", str(preset["fps"])]
    if audio_path:
        cmd += ["-c:a", preset["acodec"], "-b:a",
                preset["audio_bitrate"], "-shortest"]
    cmd += ["-movflags", "+faststart", str(output_path)]
    return cmd


def verify_loop(frames, plan):
    """Check a loop's frames against its plan before export.

    Thin wrapper over :func:`film_check.loopcheck` (imported lazily
    so the export module stays importable on its own). Returns the
    loopcheck report dict unchanged.
    """
    from film_check import loopcheck

    return loopcheck(list(frames), plan)


def frames_to_mp4(frames, output_path, preset=None, audio_path=None,
                  loop=None):
    """Encode an iterable of RGB uint8 frames to MP4 via ffmpeg.

    Frames are streamed to ffmpeg's stdin as raw RGB; no image files
    are written. Each frame must match the preset size. When ``loop``
    is a :func:`film_check.loop_plan` dict, the frames are checked
    with :func:`verify_loop` first and the encode is refused
    (``ValueError``) when the loop does not close — a looping reel
    that jumps at the seam is never exported. Returns the output
    path. Raises ``RuntimeError`` if ffmpeg fails.
    """
    if loop is not None:
        frames = list(frames)
        report = verify_loop(frames, loop)
        if not report["pass"]:
            raise ValueError("loop check failed: "
                             + "; ".join(report["failures"]))
    preset = dict(preset or VERTICAL_9_16)
    w, h = preset["width"], preset["height"]
    cmd = _ffmpeg_video_cmd(output_path, preset, audio_path)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    count = 0
    try:
        for f in frames:
            arr = np.asarray(f)
            if arr.shape != (h, w, 3):
                raise ValueError(
                    f"frame {count} has shape {arr.shape}, "
                    f"expected {(h, w, 3)}")
            proc.stdin.write(np.ascontiguousarray(arr, dtype=np.uint8)
                             .tobytes())
            count += 1
    except BrokenPipeError:
        pass
    finally:
        proc.stdin.close()
    err = proc.stderr.read()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(
            "ffmpeg failed: " + err.decode("utf-8", "replace")[-2000:])
    if count == 0:
        raise ValueError("no frames to export")
    return str(output_path)


def mux_audio(video_path, audio_path, output_path):
    """Mux an audio file over an existing video (video stream copied)."""
    from film_audio import ffmpeg_mux_command

    cmd = ffmpeg_mux_command(video_path, audio_path, output_path)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(
            "ffmpeg mux failed: "
            + proc.stderr.decode("utf-8", "replace")[-2000:])
    return str(output_path)


def ffprobe_info(path):
    """Read a media file's facts back with ffprobe (JSON).

    Returns ``{"width", "height", "fps", "duration_s", "video_codec",
    "audio_codec", "has_audio", "size_bytes", "color_space",
    "color_primaries", "color_transfer", "sample_rate_hz",
    "channels", "bitrate_kbps", "video_duration_s",
    "audio_duration_s", "stream_count"}`` -- the probe-first facts
    an edit must decide from (kajisho5/ffmpeg-skill model, MIT):
    the measured duration, frame size and rate, colour, and the
    audio layout (codec, sample rate, channels), plus each stream's
    own duration so a short audio track cannot hide behind the
    container duration. Raises ``RuntimeError`` when ffprobe cannot
    read the file.
    """
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json",
           "-show_streams", "-show_format", str(path)]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(
            "ffprobe failed: " + proc.stderr.decode("utf-8", "replace"))
    data = json.loads(proc.stdout.decode("utf-8"))
    info = {"width": None, "height": None, "fps": None,
            "duration_s": None, "video_codec": None,
            "audio_codec": None, "has_audio": False,
            "size_bytes": None, "color_space": None,
            "color_primaries": None, "color_transfer": None,
            "sample_rate_hz": None, "channels": None,
            "bitrate_kbps": None, "video_duration_s": None,
            "audio_duration_s": None, "stream_count": 0}
    fmt = data.get("format", {})
    if fmt.get("duration"):
        info["duration_s"] = float(fmt["duration"])
    if fmt.get("size"):
        info["size_bytes"] = int(fmt["size"])
    if fmt.get("bit_rate"):
        try:
            info["bitrate_kbps"] = int(fmt["bit_rate"]) // 1000
        except (TypeError, ValueError):
            pass
    streams = data.get("streams", [])
    info["stream_count"] = len(streams)
    for stream in streams:
        if stream.get("codec_type") == "video":
            info["width"] = int(stream["width"])
            info["height"] = int(stream["height"])
            info["video_codec"] = stream.get("codec_name")
            num, den = stream.get("r_frame_rate", "0/1").split("/")
            if int(den):
                info["fps"] = int(num) / int(den)
            info["color_space"] = stream.get("color_space")
            info["color_primaries"] = stream.get("color_primaries")
            info["color_transfer"] = stream.get("color_transfer")
            if stream.get("duration"):
                info["video_duration_s"] = float(stream["duration"])
        elif stream.get("codec_type") == "audio":
            info["has_audio"] = True
            info["audio_codec"] = stream.get("codec_name")
            if stream.get("sample_rate"):
                info["sample_rate_hz"] = int(stream["sample_rate"])
            if stream.get("channels"):
                info["channels"] = int(stream["channels"])
            if stream.get("duration"):
                info["audio_duration_s"] = float(stream["duration"])
    return info


def verify_output(path, preset=None, expect_audio=True,
                  min_duration_s=0.0):
    """Verify an exported file against its preset; returns a report.

    ``{"ok": bool, "checks": {...}, "info": {...}}`` — every check is
    a named boolean, so a failure says exactly what is wrong.
    """
    preset = dict(preset or VERTICAL_9_16)
    info = ffprobe_info(path)
    checks = {
        "exists": os.path.exists(path),
        "resolution": (info["width"] == preset["width"]
                       and info["height"] == preset["height"]),
        "fps": (info["fps"] is not None
                and abs(info["fps"] - preset["fps"]) < 0.5),
        "video_codec": info["video_codec"] == "h264",
        "audio_present": (info["has_audio"] if expect_audio else True),
        "audio_codec": (info["audio_codec"] == "aac"
                        if expect_audio else True),
        "duration": (info["duration_s"] is not None
                     and info["duration_s"] >= min_duration_s),
    }
    return {"ok": all(checks.values()), "checks": checks, "info": info}
