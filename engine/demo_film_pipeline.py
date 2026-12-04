"""Demo: film_pipeline — storyboard, animatic plan, stage runner.

Run:  python3 demo_film_pipeline.py
Out:  film_demo_out/pipeline_plan.json + a printed stage report.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_pipeline import (animatic_plan, make_shot, make_storyboard,
                           run_pipeline, total_duration,
                           validate_storyboard)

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
    out = os.path.join(OUT_DIR, "pipeline_plan.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"board": {"title": board.title, "fps": board.fps,
                             "width": board.width, "height": board.height},
                   "plan": plan, "report": report}, fh, indent=2)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
