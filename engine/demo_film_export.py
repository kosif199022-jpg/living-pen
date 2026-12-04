"""Demo: film_export — encode frames to MP4 and verify with ffprobe.

Run:  python3 demo_film_export.py
Out:  film_demo_out/export_demo.mp4 (12 frames, small preset) + report.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_export import (ffprobe_info, frames_to_mp4, verify_output)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    preset = {"width": 270, "height": 480, "fps": 24,
              "vcodec": "libx264", "pix_fmt": "yuv420p", "crf": 20,
              "acodec": "aac", "audio_bitrate": "192k"}
    frames = []
    for i in range(12):
        f = np.zeros((480, 270, 3), dtype=np.uint8)
        f[:, :, 0] = 30 + i * 8
        f[:, :, 1] = 120
        f[:, :, 2] = 200 - i * 6
        f[100 + i * 10:140 + i * 10, 100:170] = (255, 220, 120)
        frames.append(f)
    out = os.path.join(OUT_DIR, "export_demo.mp4")
    frames_to_mp4(frames, out, preset)
    info = ffprobe_info(out)
    print("ffprobe:", info)
    report = verify_output(out, preset, expect_audio=False,
                           min_duration_s=0.4)
    print("verify:", report["ok"], report["checks"])
    assert report["ok"], report
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
