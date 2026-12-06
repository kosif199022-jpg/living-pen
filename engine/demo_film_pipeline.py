"""Demo: film_pipeline — storyboard, animatic, whiteboard draw-on render,
scene-JSON deterministic render, paper-collage layered render.

Run:  python3 demo_film_pipeline.py
Out:  film_demo_out/pipeline_plan.json, whiteboard_input.png,
      whiteboard_drawon.mp4 + whiteboard_drawon_report.json,
      scene_json.mp4 + scene_json_report.json,
      paper_collage.mp4 + paper_collage_report.json.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_pipeline import (animatic_plan, make_shot, make_storyboard,
                           render_paper_collage_scene, render_scene_json,
                           render_whiteboard_drawon, run_pipeline,
                           total_duration, validate_storyboard)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    board = make_storyboard("Sunrise walk", [
        make_shot("s1", "Sunrise over layered hills", 3.0, "crossfade",
                  {"kind": "push-in", "zoom": 0.12}),
        make_shot("s2", "Walker crosses the hill", 3.0, "fade-black",
                  {"kind": "pan", "dx": 0.15}),
    ], fps=24, width=1080, height=1920)
    print("valid:", validate_storyboard(board))
    print("total duration:", total_duration(board), "s")
    plan = animatic_plan(board)
    for p in plan:
        print(p["shot_id"], p["start_frame"], "->", p["end_frame"],
              p["transition_out"])

    def storyboard_stage(ctx):
        ctx["plan"] = plan
        return {"shots": len(plan), "frames": sum(p["frames"] for p in plan)}

    def animatic_stage(ctx):
        return {"frames": sum(p["frames"] for p in ctx["plan"])}

    def export_stage(ctx):
        return {"format": "1080x1920 24fps"}

    report = run_pipeline([
        ("storyboard", storyboard_stage),
        ("animatic", animatic_stage),
        ("export", export_stage),
    ])
    print("pipeline ok:", report["ok"])
    for s in report["stages"]:
        print(" ", s["stage"], s["status"], s["detail"])
    # Whiteboard draw-on: a finished line drawing rendered stroke by
    # stroke into a real MP4 (the executable ink-component path).
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (540, 960), (255, 255, 255))
    d = ImageDraw.Draw(img)
    ink = (30, 30, 90)
    d.ellipse([380, 70, 480, 170], outline=(200, 120, 20), width=7)
    for x1, y1, x2, y2 in [(430, 30, 430, 55), (495, 120, 520, 120),
                           (365, 120, 340, 120), (480, 55, 500, 35),
                           (380, 55, 360, 35)]:
        d.line([x1, y1, x2, y2], fill=(200, 120, 20), width=7)
    d.arc([60, 110, 240, 210], start=180, end=360, fill=ink, width=7)
    d.line([60, 160, 240, 160], fill=ink, width=7)
    d.rectangle([140, 480, 400, 760], outline=ink, width=8)
    d.line([110, 480, 270, 340], fill=(160, 40, 40), width=9)
    d.line([270, 340, 430, 480], fill=(160, 40, 40), width=9)
    d.rectangle([235, 610, 305, 760], outline=ink, width=7)
    d.ellipse([255, 680, 270, 695], fill=ink)
    d.rectangle([165, 530, 225, 590], outline=ink, width=6)
    d.line([90, 760, 90, 620], fill=(40, 110, 50), width=9)
    d.ellipse([35, 500, 145, 625], outline=(40, 110, 50), width=7)
    d.line([40, 800, 500, 800], fill=ink, width=8)
    for x in range(70, 500, 55):
        d.line([x, 800, x - 14, 845], fill=(40, 110, 50), width=6)
    input_png = os.path.join(OUT_DIR, "whiteboard_input.png")
    img.save(input_png)
    drawon = render_whiteboard_drawon(
        input_png, os.path.join(OUT_DIR, "whiteboard_drawon.mp4"),
        duration=4.0, fps=24, hold_seconds=1.0, overwrite=True)
    print("whiteboard draw-on:", drawon["component_count"], "components,",
          drawon["ink_pixels"], "ink px,", drawon["frames"], "frames")
    print("wrote", drawon["out_mp4"], drawon["sha256"][:16])
    with open(os.path.join(OUT_DIR, "whiteboard_drawon_report.json"),
              "w", encoding="utf-8") as fh:
        json.dump(drawon, fh, indent=2)

    # Scene-JSON deterministic render (tmd-anim model): an agent-written
    # scene JSON project rendered by one pure drawFrame(project, t) path
    # shared by preview and export.
    project = {
        "width": 540, "height": 960, "background": [245, 235, 215],
        "scenes": [
            {"id": "title", "start": 0.0, "end": 2.0, "elements": [
                {"kind": "ellipse", "x": 220, "y": 120, "w": 100,
                 "h": 100, "fill": [200, 120, 20]},
                {"kind": "text", "x": 150, "y": 300, "text": "SUNRISE",
                 "size": 64, "fill": [30, 30, 90]},
                {"kind": "line", "x1": 60, "y1": 400, "x2": 480, "y2": 400,
                 "fill": [160, 40, 40], "width": 6},
            ]},
            {"id": "walk", "start": 2.0, "end": 4.0, "elements": [
                {"kind": "rect", "x": 0, "y": 700, "w": 540, "h": 260,
                 "fill": [40, 110, 50]},
                {"kind": "ellipse", "x": 220, "y": 120, "w": 100,
                 "h": 100, "fill": [200, 120, 20]},
                {"kind": "text", "x": 170, "y": 500, "text": "WALK",
                 "size": 64, "fill": [30, 30, 90]},
            ]},
        ],
    }
    scene_json = render_scene_json(
        project, os.path.join(OUT_DIR, "scene_json.mp4"),
        fps=24, overwrite=True)
    print("scene JSON render:", scene_json["scenes"], "scenes,",
          scene_json["elements"], "elements,", scene_json["frames"],
          "frames, deterministic:", scene_json["deterministic"])
    print("wrote", scene_json["out_mp4"], scene_json["sha256"][:16])
    with open(os.path.join(OUT_DIR, "scene_json_report.json"),
              "w", encoding="utf-8") as fh:
        json.dump(scene_json, fh, indent=2)

    # Paper-collage layered render (paper-collage-video model): torn
    # paper pieces with cream fringe and soft shadow, slow push-in
    # with depth parallax, drawn by one pure drawFrame(t) path.
    collage = {
        "width": 540, "height": 960, "background": "#F5EBD7",
        "duration": 3.0,
        "layers": [
            {"name": "sky", "z": 0, "depth": 0.1,
             "box": [0, 0, 540, 960], "fill": "#E8D9B0"},
            {"name": "hill", "z": 1, "depth": 0.5,
             "box": [0, 640, 540, 320], "fill": "#286E32"},
            {"name": "sun", "z": 2, "depth": 0.9,
             "box": [380, 80, 120, 120], "fill": "#C87820",
             "enter_seconds": 0.5},
        ],
    }
    paper_collage = render_paper_collage_scene(
        collage, os.path.join(OUT_DIR, "paper_collage.mp4"),
        fps=24, overwrite=True)
    print("paper collage:", paper_collage["layers"], "layers,",
          paper_collage["frames"], "frames, deterministic:",
          paper_collage["deterministic"])
    print("wrote", paper_collage["out_mp4"], paper_collage["sha256"][:16])
    with open(os.path.join(OUT_DIR, "paper_collage_report.json"),
              "w", encoding="utf-8") as fh:
        json.dump(paper_collage, fh, indent=2)

    out = os.path.join(OUT_DIR, "pipeline_plan.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"board": {"title": board.title, "fps": board.fps,
                             "width": board.width, "height": board.height},
                   "plan": plan, "report": report,
                   "whiteboard_drawon": drawon,
                   "scene_json": scene_json,
                   "paper_collage": paper_collage}, fh, indent=2)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
