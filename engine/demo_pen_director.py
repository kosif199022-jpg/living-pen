# -*- coding: utf-8 -*-
"""Demo: Director mode directs a portrait of the owner, then critiques a
deliberately violating result and revises the prompt.

Run:  python3 demo_pen_director.py
Exit code 0. No network, no image generation — the Pen writes the prompt
and the critique; an external image model would do the painting.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pen_director import direct, critique  # noqa: E402


def main():
    # 1. Direct: a portrait of the owner, as he usually appears.
    direction = direct(
        "the owner, a man with curly dark hair, in his everyday grey shirt",
    )
    print("== SHOT PLAN (Collier rules) ==")
    for key in ("view", "framing", "light", "palette", "background",
                "style", "mood", "subject"):
        print("  %s: %s" % (key, direction["shot_plan"][key]))
    print("  rules applied: %s" % ", ".join(direction["rules_applied"]))
    print()
    print("== IMAGE PROMPT ==")
    print(direction["image_prompt"])
    print()
    print("== NEGATIVE PROMPT ==")
    print(direction["negative_prompt"])
    print()

    # 2. Critique: observations of a generated image that violates the
    # direction on purpose (frontal, harsh flash, busy background,
    # caricature, flat black shadows) while keeping the likeness.
    observations = {
        "likeness": "recognizable, faithful likeness of the sitter",
        "usual_appearance": "grey shirt, as usual",
        "view": "frontal, front view",
        "background": "busy patterned wall with objects in the background",
        "light": "harsh flash from the front",
        "caricature": "exaggerated nose, caricature-like",
        "shadow": "flat black shadow, solid black mass",
    }
    result = critique(observations, direction)
    print("== CRITIQUE ==")
    print("verdict: %s" % result["verdict"])
    for check in result["checks"]:
        print("  [%s] %-16s %-7s %s" % (check["rule"], check["aspect"],
                                        check["status"], check["note"]))
    print()
    print("== REVISED PROMPT ==")
    print(result["revised_prompt"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
