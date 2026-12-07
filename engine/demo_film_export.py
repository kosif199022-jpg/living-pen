"""Demo: film_export — encode frames to MP4 and verify with ffprobe.

Run:  python3 demo_film_export.py
Out:  film_demo_out/export_demo.mp4 (12 frames, small preset) + report,
      film_demo_out/export_loop_demo.mp4 (12-frame hold loop, checked
      with loopcheck before encoding) + export_loop_report.json.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_check import loop_plan, loopcheck
from film_export import (ffprobe_info, frames_to_mp4, verify_loop,
                         verify_output)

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

    # --- loop demo: a hold loop that closes pixel-exactly ---------------
    # A bar slides out and back, then the film holds on frame 0 for the
    # last 2 frames (the lockup). The encode refuses a broken loop.
    plan = loop_plan("hold", 0.5, fps=24, hold_frames=2)
    loop_frames = []
    for x in [0, 10, 20, 30, 40, 50, 40, 30, 20, 10, 0, 0]:
        f = np.zeros((480, 270, 3), dtype=np.uint8)
        f[:, :, 0] = 30
        f[:, :, 1] = 120
        f[:, :, 2] = 200
        f[200:280, 100 + x:140 + x] = (255, 220, 120)
        loop_frames.append(f)
    check = verify_loop(loop_frames, plan)
    print("loopcheck (hold):", check)
    assert check["pass"], check
    # A cycle loop: one whole sine pulse over 12 frames, seam as smooth
    # as any other instant.
    cycle_plan = loop_plan("cycle", 0.5, fps=24, periods_frames=(12,))
    cycle_frames = []
    for i in range(12):
        v = int(round(128 + 100 * math.sin(2.0 * math.pi * i / 12)))
        cycle_frames.append(np.full((480, 270, 3), v, dtype=np.uint8))
    cycle_check = loopcheck(cycle_frames, cycle_plan)
    print("loopcheck (cycle):", cycle_check)
    assert cycle_check["pass"], cycle_check
    loop_out = os.path.join(OUT_DIR, "export_loop_demo.mp4")
    frames_to_mp4(loop_frames, loop_out, preset, loop=plan)
    loop_info = ffprobe_info(loop_out)
    loop_report = verify_output(loop_out, preset, expect_audio=False,
                                min_duration_s=0.4)
    assert loop_report["ok"], loop_report
    with open(loop_out, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    report_path = os.path.join(OUT_DIR, "export_loop_report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump({"hold_loop": check, "cycle_loop": cycle_check,
                   "loop_plan": plan, "cycle_plan": cycle_plan,
                   "mp4_sha256": sha, "ffprobe": loop_info,
                   "verify": loop_report["checks"]},
                  fh, indent=2, sort_keys=True)
    print("wrote", loop_out, sha)
    print("wrote", report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
