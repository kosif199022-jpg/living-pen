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
]

VERTICAL_9_16 = {"width": 1080, "height": 1920, "fps": 24,
                 "vcodec": "libx264", "pix_fmt": "yuv420p",
                 "crf": 20, "acodec": "aac", "audio_bitrate": "192k"}
WIDESCREEN_16_9 = {"width": 1920, "height": 1080, "fps": 24,
                   "vcodec": "libx264", "pix_fmt": "yuv420p",
                   "crf": 20, "acodec": "aac", "audio_bitrate": "192k"}
_PRESETS = {"9:16": VERTICAL_9_16, "16:9": WIDESCREEN_16_9,
            "vertical": VERTICAL_9_16, "widescreen": WIDESCREEN_16_9}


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
    cmd += ["-c:v", preset["vcodec"], "-pix_fmt", preset["pix_fmt"],
            "-crf", str(preset["crf"]), "-r", str(preset["fps"])]
    if audio_path:
        cmd += ["-c:a", preset["acodec"], "-b:a",
                preset["audio_bitrate"], "-shortest"]
    cmd += ["-movflags", "+faststart", str(output_path)]
    return cmd


def frames_to_mp4(frames, output_path, preset=None, audio_path=None):
    """Encode an iterable of RGB uint8 frames to MP4 via ffmpeg.

    Frames are streamed to ffmpeg's stdin as raw RGB; no image files
    are written. Each frame must match the preset size. Returns the
    output path. Raises ``RuntimeError`` if ffmpeg fails.
    """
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
    "audio_codec", "has_audio", "size_bytes"}``. Raises
    ``RuntimeError`` when ffprobe cannot read the file.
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
            "size_bytes": None}
    fmt = data.get("format", {})
    if fmt.get("duration"):
        info["duration_s"] = float(fmt["duration"])
    if fmt.get("size"):
        info["size_bytes"] = int(fmt["size"])
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            info["width"] = int(stream["width"])
            info["height"] = int(stream["height"])
            info["video_codec"] = stream.get("codec_name")
            num, den = stream.get("r_frame_rate", "0/1").split("/")
            if int(den):
                info["fps"] = int(num) / int(den)
        elif stream.get("codec_type") == "audio":
            info["has_audio"] = True
            info["audio_codec"] = stream.get("codec_name")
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
