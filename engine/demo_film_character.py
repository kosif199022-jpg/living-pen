"""Demo: film_character — walker cycle, breathing, bird on a C-curve.

Run:  python3 demo_film_character.py
Out:  film_demo_out/character_sheet.png (walker phases + bird).
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_character import (apply_squash_stretch, bird_on_c_curve,
                            breathing_stretch, draw_bird, draw_walker,
                            walk_cycle_phase)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")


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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
