"""Demo: film_lighting — day/dusk/night, vignette, glow, grade.

Run:  python3 demo_film_lighting.py
Out:  film_demo_out/lighting_grades.png (day/dusk/night + grade).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_lighting import (glow, grade_dual_scheme, time_of_day, vignette)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")


def test_frame(w=360, h=240):
    img = Image.new("RGB", (w, h), (140, 180, 220))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 170, w, h], fill=(80, 130, 90))
    d.ellipse([250, 40, 310, 100], fill=(255, 220, 120))
    d.rectangle([40, 100, 120, 170], fill=(190, 100, 70))
    return np.asarray(img)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    base = test_frame()
    variants = [
        ("day", time_of_day(base, "day")),
        ("dusk", time_of_day(base, "dusk")),
        ("night", time_of_day(base, "night")),
        ("grade+glow+vig",
         vignette(glow(grade_dual_scheme(base, 35, 210), strength=0.5))),
    ]
    sheet = Image.new("RGB", (360 * 4 + 30, 240), (255, 255, 255))
    for i, (name, frame) in enumerate(variants):
        print(name, "mean", frame.mean(axis=(0, 1)).round(1))
        sheet.paste(Image.fromarray(frame), (i * 370, 0))
    out = os.path.join(OUT_DIR, "lighting_grades.png")
    sheet.save(out)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
