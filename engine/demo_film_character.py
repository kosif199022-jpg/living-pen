"""Demo: film_character — walker cycle, breathing, bird on a C-curve,
plus the live-face recipe (rossark-motion-skill model): a sampled
lid/mouth/gaze strip over one live-face loop.

Run:  python3 demo_film_character.py
Out:  film_demo_out/character_sheet.png (walker phases + bird),
      film_demo_out/live_face_sheet.png (lid/mouth/gaze tracks),
      film_demo_out/live_face_report.json (plan + check report).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_character import (apply_squash_stretch, bird_on_c_curve,
                            breathing_stretch, draw_bird, draw_walker,
                            live_face_plan, live_face_report,
                            live_face_sample, live_face_text,
                            walk_cycle_phase)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")


def _draw_track(draw, box, values, v_min, v_max, colour, label, font):
    """One labelled value track: polyline of *values* over *box*."""
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], outline=(180, 175, 165))
    mid = y0 + (y1 - y0) * (1.0 - (0.0 - v_min) / (v_max - v_min))
    if v_min < 0.0 < v_max:
        draw.line([(x0, mid), (x1, mid)], fill=(200, 195, 185))
    n = len(values)
    pts = []
    for i, v in enumerate(values):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        y = y0 + (y1 - y0) * (1.0 - (v - v_min) / (v_max - v_min))
        pts.append((x, y))
    draw.line(pts, fill=colour, width=2)
    draw.text((x0 + 4, y0 + 3), label, fill=(60, 55, 50), font=font)


def live_face_sheet(plan, out_png, out_json):
    """Sample one live-face loop; draw its tracks; write PNG + JSON."""
    report = live_face_report(plan)
    loop_s = plan["loop_s"]
    steps = 240
    times = [loop_s * i / (steps - 1) for i in range(steps)]
    lids = [live_face_sample(plan, t)["lid_open"] for t in times]
    mouths = [live_face_sample(plan, t)["mouth_open"] for t in times]
    gazes = [live_face_sample(plan, t)["gaze"][0] for t in times]
    img = Image.new("RGB", (840, 380), (245, 240, 230))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    draw.text((10, 8), live_face_text(plan), fill=(40, 35, 30), font=font)
    _draw_track(draw, (60, 40, 820, 130), lids, 0.0, 1.0,
                (30, 110, 110), "lid open 0..1 (blink: close 0.11 s,"
                " hold 0.04 s, reopen 0.19 s)", font)
    _draw_track(draw, (60, 150, 820, 240), mouths, 0.0, 0.7,
                (150, 60, 40), "mouth open 0..0.7 (%d syllables x 0.18 s)"
                % plan["mouth"]["syllables"], font)
    _draw_track(draw, (60, 260, 820, 350), gazes, -1.0, 1.0,
                (60, 60, 150), "gaze x -1..1 (glide 0.5 s, hold >= 1 s)",
                font)
    for box_top in (40, 150, 260):
        draw.text((8, box_top + 35), "0", fill=(60, 55, 50), font=font)
    draw.text((60, 362), "t = 0 .. %.2f s (one loop, last key = first)"
              % loop_s, fill=(60, 55, 50), font=font)
    img.save(out_png)
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    return report


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet = Image.new("RGBA", (200 * 4 + 40, 260 + 90), (245, 240, 230, 255))
    for i, phase in enumerate((0.0, 0.25, 0.5, 0.75)):
        sprite = draw_walker(phase=phase, blink=(i == 2), wave=(i == 3))
        # Idle breathing on the last frame: stretch tall, area kept.
        if i == 3:
            sprite = apply_squash_stretch(
                sprite, breathing_stretch(1.0))
        sheet.paste(Image.fromarray(sprite), (10 + i * 210, 10),
                    Image.fromarray(sprite))
    # Bird flying its C-curve, three moments.
    for i, t in enumerate((0.0, 1.5, 3.0)):
        x, y, ang = bird_on_c_curve(t, 3.0, (840, 350))
        bird = draw_bird(wing_phase=walk_cycle_phase(t, 3.0))
        sheet.paste(Image.fromarray(bird),
                    (10 + i * 210, 280), Image.fromarray(bird))
        print(f"bird t={t}: x={x:.0f} y={y:.0f} angle={ang:.1f}")
    out = os.path.join(OUT_DIR, "character_sheet.png")
    sheet.convert("RGB").save(out)
    print("wrote", out)
    # Live face: one loop, talking, neutral feeling.
    plan = live_face_plan(seed=7, feeling="neutral", talking=True,
                          syllables=10)
    report = live_face_sheet(
        plan,
        os.path.join(OUT_DIR, "live_face_sheet.png"),
        os.path.join(OUT_DIR, "live_face_report.json"))
    print(live_face_text(plan))
    print("wrote", os.path.join(OUT_DIR, "live_face_sheet.png"))
    print("wrote", os.path.join(OUT_DIR, "live_face_report.json"))
    return 0 if report["passes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
