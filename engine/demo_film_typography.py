"""Demo: live-lyrics scroll (motionboard lyrics-animation recipe).

Renders the scroll at nine sampled times as a 3x3 contact sheet
(360x640 thumbnails of the 1080x1920 frame) plus a JSON report with
the plan, the sampled frames and the check result.

Out:  film_demo_out/live_lyrics_scroll_sheet.png
       film_demo_out/live_lyrics_scroll_report.json
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from film_typography import (
    LYRICS_ACCENT,
    live_lyrics_check,
    live_lyrics_frame,
    live_lyrics_plan,
)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "film_demo_out")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = (23, 19, 31, 255)
CORAL = (255, 91, 121, 255)
GREY = (150, 150, 160, 255)

LINES = ["Hold on", "Stay with me", "Through the night",
         "We will find", "The morning light", "Together"]
SAMPLE_TIMES = [0.5, 1.6, 1.85, 2.1, 2.8, 4.0, 5.05, 6.4, 7.0]
THUMB_W, THUMB_H = 360, 640


def _font(px):
    try:
        return ImageFont.truetype(FONT_PATH, max(8, int(px)))
    except OSError:
        return ImageFont.load_default()


def _heart_positions(count, width, height):
    """Deterministic scatter for the burst (demo placement only)."""
    return [((i * 97) % (width - 60) + 30,
             50 + (i * 53) % 130) for i in range(count)]


def render_frame(plan, t):
    """One 360x640 thumbnail of the scroll at time ``t``."""
    frame = live_lyrics_frame(plan, t)
    img = Image.new("RGBA", (THUMB_W, THUMB_H), BG)
    d = ImageDraw.Draw(img)
    s = THUMB_W / plan["frame_width"]  # 1/3 at 1080x1920
    # Coral anchor rule at the active line's y.
    ay = int(plan["active_y_px"] * s)
    d.line([(20, ay), (THUMB_W - 20, ay)], fill=(255, 91, 121, 90), width=2)
    for row in frame["rows"]:
        layer = Image.new("RGBA", (THUMB_W, THUMB_H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        size = 64 * row["scale"] * s
        font = _font(size)
        words = row["words"]
        widths = [ld.textlength(w["word"], font=font) for w in words]
        gap = ld.textlength(" ", font=font)
        total = sum(widths) + gap * max(0, len(words) - 1)
        x = (THUMB_W - total) / 2.0
        y = row["y"] * s - size / 2.0
        for w, wd in zip(words, widths):
            alpha = int(round(w["opacity"] * 255))
            ld.text((x, y), w["word"], font=font,
                    fill=(255, 255, 255, alpha))
            x += wd + gap
        if row["blur_px"] > 0:
            layer = layer.filter(
                ImageFilter.GaussianBlur(row["blur_px"] * s))
        img.alpha_composite(layer)
    if frame["hearts_visible"]:
        hd = ImageDraw.Draw(img)
        for (hx, hy), size in zip(
                _heart_positions(len(frame["hearts"]), THUMB_W, THUMB_H),
                frame["hearts"]):
            r = max(3.0, size * s / 2.0)
            hd.ellipse([hx - r, hy - r, hx + r, hy + r], fill=CORAL)
    label = f"t={t:.2f}s · active {frame['active_index']} · " \
            f"beat {frame['beat_phase']:.2f}"
    d.text((12, 12), label, font=_font(20), fill=GREY)
    return img.convert("RGB")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    plan = live_lyrics_plan(LINES)
    violations = live_lyrics_check(plan)
    sheet = Image.new("RGB", (THUMB_W * 3, THUMB_H * 3), (10, 8, 14))
    sampled = []
    for k, t in enumerate(SAMPLE_TIMES):
        frame = live_lyrics_frame(plan, t)
        thumb = render_frame(plan, t)
        sheet.paste(thumb, ((k % 3) * THUMB_W, (k // 3) * THUMB_H))
        sampled.append({
            "t": t,
            "active_index": frame["active_index"],
            "beat_phase": frame["beat_phase"],
            "hearts_visible": frame["hearts_visible"],
            "rows": [{"index": r["index"], "y": round(r["y"], 1),
                      "scale": r["scale"], "opacity": r["opacity"],
                      "blur_px": r["blur_px"],
                      "word_opacities": [w["opacity"]
                                         for w in r["words"]]}
                     for r in frame["rows"]],
        })
    sheet_path = os.path.join(OUT_DIR, "live_lyrics_scroll_sheet.png")
    sheet.save(sheet_path)
    with open(sheet_path, "rb") as fh:
        sheet_sha = hashlib.sha256(fh.read()).hexdigest()
    report = {
        "lines": plan["lines"],
        "step_times": plan["step_times"],
        "duration_s": plan["duration_s"],
        "active_y_px": plan["active_y_px"],
        "travel_px": plan["travel_px"],
        "accent": LYRICS_ACCENT,
        "sampled_times": SAMPLE_TIMES,
        "samples": sampled,
        "violations": violations,
        "ok": not violations,
        "sheet": "live_lyrics_scroll_sheet.png",
        "sheet_sha256": sheet_sha,
    }
    report_path = os.path.join(OUT_DIR, "live_lyrics_scroll_report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(f"sheet: {sheet_path} sha256 {sheet_sha[:8]}...")
    print(f"report: {report_path}")
    print(f"steps: {plan['step_times']} duration: {plan['duration_s']}s")
    print(f"check: {'OK' if not violations else violations}")
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
