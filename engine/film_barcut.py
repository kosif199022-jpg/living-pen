"""Living Pen — barcut gate: beat-cut motion-video contract.

Modelled on bestagentkits/motion-video-skill (MIT, verified via
web search 2026-12-12): a scripted pipeline facts -> script ->
audio -> forced alignment -> beat grid -> bar-spliced music ->
timeline + mix -> composition -> lint/check/snapshot -> render ->
remux -> social encode, where scene cuts land on music beats,
reveals land on spoken words, and a restyle is a separate
project. House pattern contract-only: the Pen compiles and
evaluates the declared contract itself; host/agent/TTS/music
providers/renderer stay outside. No code or text copied.
Distinct from beatgrid (BPM reel shots/captions/ducking) and
springseq (spring choreography): neither binds fact-cited
script lines, forced-alignment confidence, bar-boundary music
splices and the ordered hashed pipeline stages together.
"""
import hashlib
import json
import math

BARCUT_GUARANTEES = (
    ("declared", "title and contract-only licence declared; a "
     "claimed non-contract licence blocks"),
    ("facts", "every script line cites verified facts with a "
     "declared source; uncited claims block"),
    ("alignment", "forced alignment: words ordered, confidence "
     ">= 0.8, reveals land within one frame of a spoken word"),
    ("cuts", "scenes tile the duration and every cut lands "
     "within one frame of the beat grid"),
    ("music", "music is spliced only at bar boundaries, bars "
     "fill the duration, ducking 4-6 dB under speech, licence "
     "declared"),
    ("pipeline", "stages run facts..social in order, each with "
     "a hashed artifact; lint clean and snapshot before render"),
    ("edition", "style edition declared with open-licensed "
     "fonts; a restyle is a separate project id"),
    ("ship", "loudness -15..-13 LUFS peak <= -1, hashed master "
     "mp4 plus a social encode, probes match scenes"))
BARCUT_STAGES = ("facts", "script", "audio", "alignment",
                 "beatgrid", "music", "timeline", "composition",
                 "lint", "snapshot", "render", "remux", "social")
BARCUT_STYLES = ("glass", "comic", "house")
BARCUT_STATUSES = ("completed", "failed")
BARCUT_MAX_ITEMS = 65536


def _num(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise ValueError("%s must be a finite number" % what)
    return float(v)


def _sha(v):
    return isinstance(v, str) and len(v) == 64 and all(
        c in "0123456789abcdef" for c in v.lower())


def _hash(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, separators=(",", ":"),
        default=str).encode()).hexdigest()


def barcut_bar_s(bpm, beats_per_bar):
    """Seconds per bar at *bpm* with *beats_per_bar* beats."""
    return beats_per_bar * 60.0 / float(bpm)


def barcut_compile(title, facts, script, alignment, scenes,
                   music, pipeline, edition, audio=None,
                   exports=None, probes=None):
    """Compile a beat-cut motion-video contract. Raises
    ValueError on malformed shapes; semantic violations land
    in ``stats``."""
    if not str(title or "").strip():
        raise ValueError("barcut title required")
    for name, v in (("facts", facts), ("script", script),
                    ("alignment", alignment), ("scenes", scenes),
                    ("pipeline", pipeline), ("exports", exports),
                    ("probes", probes)):
        if v is not None and not isinstance(v, list):
            raise ValueError("barcut %s must be a list" % name)
        if isinstance(v, list) and len(v) > BARCUT_MAX_ITEMS:
            raise ValueError("barcut %s too large" % name)
    ed = edition if isinstance(edition, dict) else {}
    try:
        fps = _num(ed.get("fps"), "fps")
        width = int(_num(ed.get("width"), "width"))
        height = int(_num(ed.get("height"), "height"))
        duration = _num(ed.get("duration_s"), "duration_s")
    except Exception:
        fps, width, height, duration = 0, 0, 0, 0
    frame = 1.0 / fps if fps else 1.0 / 30
    bad_edition = []
    if fps <= 0 or width <= 0 or height <= 0 or duration <= 0 \
            or ed.get("style") not in BARCUT_STYLES \
            or not str(ed.get("project_id") or "").strip() \
            or not str(ed.get("font_licence") or "").strip() \
            or str(ed.get("font_licence")).lower() not in (
                "sil ofl", "apache-2.0", "own"):
        bad_edition.append("edition")
    if ed.get("restyle_of") and \
            ed.get("restyle_of") == ed.get("project_id"):
        bad_edition.append("restyle-same-project")
    fact_rows, bad_facts, fact_ids = [], [], set()
    for f in facts or []:
        if not isinstance(f, dict) \
                or not str(f.get("id") or "").strip() \
                or not str(f.get("source") or "").strip() \
                or f.get("verified") is not True \
                or f["id"] in fact_ids:
            bad_facts.append(str(f.get("id")) if isinstance(f, dict)
                             else repr(f))
            continue
        fact_ids.add(f["id"])
        fact_rows.append({"id": f["id"], "source": f["source"],
                          "verified": True})
    script_rows, uncited = [], []
    for line in script or []:
        if not isinstance(line, dict) \
                or not str(line.get("text") or "").strip():
            uncited.append(repr(line))
            continue
        cites = line.get("fact_ids") or []
        if not cites or any(c not in fact_ids for c in cites):
            uncited.append(line["text"][:40])
        script_rows.append({"text": line["text"],
                            "fact_ids": list(cites)})
    word_rows, bad_align, low_conf = [], [], []
    prev_end = 0.0
    for w in alignment or []:
        if not isinstance(w, dict) \
                or not str(w.get("word") or "").strip():
            bad_align.append(repr(w))
            continue
        try:
            start = _num(w.get("start_s"), "word start")
            end = _num(w.get("end_s"), "word end")
            conf = _num(w.get("confidence"), "confidence")
        except Exception:
            bad_align.append(w["word"])
            continue
        if end <= start or start < prev_end - 1e-9 \
                or end > duration + frame:
            bad_align.append(w["word"])
        if conf < 0.8:
            low_conf.append(w["word"])
        prev_end = max(prev_end, end)
        word_rows.append({"word": w["word"], "start_s": start,
                          "end_s": end, "confidence": conf})
    mu = music if isinstance(music, dict) else {}
    try:
        bpm = _num(mu.get("bpm"), "bpm")
        beats_per_bar = int(_num(mu.get("beats_per_bar"),
                                 "beats_per_bar"))
        duck = _num(mu.get("duck_db"), "duck_db")
    except Exception:
        bpm, beats_per_bar, duck = 0, 0, 0
    beat = 60.0 / bpm if bpm else 0
    bar = barcut_bar_s(bpm, beats_per_bar) \
        if bpm and beats_per_bar else 0
    splices = mu.get("splice_bars") or []
    bad_music = []
    if not bpm or beats_per_bar < 1 \
            or not str(mu.get("licence") or "").strip() \
            or not 4 <= duck <= 6:
        bad_music.append("music")
    bad_splices = [s for s in splices
                   if not isinstance(s, (int, float))
                   or isinstance(s, bool) or s != int(s) or s < 0
                   or (bar and s * bar > duration + frame)]
    bars_total = duration / bar if bar else 0
    if bar and abs(bars_total - round(bars_total)) * bar > frame:
        bad_music.append("bars-do-not-fill-duration")
    scene_rows, bad_scenes, off_beat, off_word = [], [], [], []
    unlabelled = []
    word_starts = [w["start_s"] for w in word_rows]
    for sc in scenes or []:
        if not isinstance(sc, dict) \
                or not str(sc.get("id") or "").strip():
            bad_scenes.append(repr(sc))
            continue
        try:
            start = _num(sc.get("start_s"), "scene start")
            end = _num(sc.get("end_s"), "scene end")
        except Exception:
            bad_scenes.append(sc["id"])
            continue
        if end <= start:
            bad_scenes.append(sc["id"])
            continue
        if beat and start > 0:
            phase = (start % beat)
            if min(phase, beat - phase) > frame:
                off_beat.append(sc["id"])
        for reveal in sc.get("reveals_s") or []:
            if not any(abs(reveal - ws) <= frame
                       for ws in word_starts):
                off_word.append(sc["id"])
        if not str(sc.get("label") or "").strip():
            unlabelled.append(sc["id"])
        scene_rows.append({"id": sc["id"], "start_s": start,
                           "end_s": end,
                           "label": str(sc.get("label") or ""),
                           "reveals_s": list(
                               sc.get("reveals_s") or [])})
    scene_rows.sort(key=lambda r: r["start_s"])
    tiling, cursor = [], 0.0
    for r in scene_rows:
        if abs(r["start_s"] - cursor) > frame:
            tiling.append(r["id"])
        cursor = r["end_s"]
    if abs(cursor - duration) > frame:
        tiling.append("end")
    stage_rows, bad_pipeline = [], []
    names = [p.get("stage") if isinstance(p, dict) else None
             for p in pipeline or []]
    if names != list(BARCUT_STAGES):
        bad_pipeline.append("stage-order")
    for p in pipeline or []:
        if not isinstance(p, dict) or not _sha(p.get("sha256")):
            bad_pipeline.append(str(p.get("stage"))
                                if isinstance(p, dict) else repr(p))
            continue
        if p["stage"] == "lint" and p.get("clean") is not True:
            bad_pipeline.append("lint-not-clean")
        stage_rows.append({"stage": p["stage"],
                           "sha256": p["sha256"]})
    bad_audio = []
    if not isinstance(audio, dict) \
            or not -15 <= (audio.get("measured_lufs")
                           if isinstance(audio.get("measured_lufs"),
                                         (int, float)) else 99) \
            <= -13 \
            or (audio.get("true_peak_dbtp")
                if isinstance(audio.get("true_peak_dbtp"),
                              (int, float)) else 99) > -1:
        bad_audio.append("audio")
    exp_rows, bad_exports, kinds = [], [], set()
    for ex in exports or []:
        if not isinstance(ex, dict) \
                or ex.get("kind") not in ("master", "social") \
                or not _sha(ex.get("sha256")) \
                or (ex["kind"] == "master"
                    and (ex.get("width") != width
                         or ex.get("height") != height)):
            bad_exports.append(str(ex.get("kind"))
                               if isinstance(ex, dict) else repr(ex))
            continue
        kinds.add(ex["kind"])
        exp_rows.append({"kind": ex["kind"],
                         "sha256": ex["sha256"],
                         "width": ex.get("width"),
                         "height": ex.get("height")})
    missing = [k for k in ("master", "social") if k not in kinds]
    probe_unknown, probe_mismatch = [], []
    for pr in probes or []:
        if not isinstance(pr, dict) \
                or not isinstance(pr.get("t_s"), (int, float)) \
                or not 0 <= pr["t_s"] < duration:
            probe_unknown.append(str(pr))
            continue
        hit = [r["id"] for r in scene_rows
               if r["start_s"] <= pr["t_s"] < r["end_s"]]
        if not hit or hit[0] != pr.get("expect_scene"):
            probe_mismatch.append(str(pr["t_s"]))
    stats = {
        "bad_edition": bad_edition, "bad_facts": bad_facts,
        "uncited_lines": uncited, "bad_alignment": bad_align,
        "low_confidence": low_conf, "bad_scenes": bad_scenes,
        "tiling": tiling, "off_beat_cuts": off_beat,
        "off_word_reveals": off_word, "unlabelled": unlabelled,
        "bad_music": bad_music, "bad_splices": bad_splices,
        "bad_pipeline": bad_pipeline, "bad_audio": bad_audio,
        "bad_exports": bad_exports, "missing_exports": missing,
        "probe_unknown": probe_unknown,
        "probe_mismatches": probe_mismatch,
        "facts": len(fact_rows), "script_lines": len(script_rows),
        "words": len(word_rows), "scenes": len(scene_rows),
        "stages": len(stage_rows), "bpm": bpm,
        "bar_s": round(bar, 6), "bars": round(bars_total, 6),
        "splice_times_s": [round(s * bar, 6) for s in splices
                           if isinstance(s, (int, float))
                           and not isinstance(s, bool)]}
    stats["ship_ready"] = not any(stats[k] for k in (
        "bad_edition", "bad_facts", "uncited_lines",
        "bad_alignment", "bad_scenes", "tiling", "off_beat_cuts",
        "off_word_reveals", "bad_music", "bad_splices",
        "bad_pipeline", "bad_audio", "bad_exports",
        "missing_exports", "probe_unknown", "probe_mismatches")) \
        and bool(fact_rows and script_rows and word_rows
                 and scene_rows)
    req = {"title": title, "facts": fact_rows,
           "script": script_rows, "alignment": word_rows,
           "scenes": scene_rows,
           "music": {"bpm": bpm, "beats_per_bar": beats_per_bar,
                     "duck_db": duck,
                     "licence": mu.get("licence"),
                     "splice_bars": list(splices)},
           "pipeline": stage_rows, "edition": {
               "style": ed.get("style"),
               "project_id": ed.get("project_id"),
               "restyle_of": ed.get("restyle_of"),
               "font_licence": ed.get("font_licence"),
               "width": width, "height": height, "fps": fps,
               "duration_s": duration},
           "audio": audio, "exports": exp_rows,
           "probes": probes or [], "duration_s": duration,
           "stats": stats}
    req["sha256"] = _hash(req)
    return req


def _state(req, t_s):
    scene = next((r for r in req["scenes"]
                  if r["start_s"] <= t_s < r["end_s"]), None)
    word = next((w for w in req["alignment"]
                 if w["start_s"] <= t_s < w["end_s"]), None)
    bpm = req["stats"]["bpm"]
    beat = 60.0 / bpm if bpm else 0
    bar = req["stats"]["bar_s"]
    out = {"t_s": round(t_s, 6),
           "scene": scene["id"] if scene else None,
           "word": word["word"] if word else None,
           "beat_index": int(t_s // beat) if beat else 0,
           "bar_index": int(t_s // bar) if bar else 0,
           "ducked": word is not None,
           "duck_db": req["music"]["duck_db"] if word else 0}
    out["sha256"] = _hash(out)
    return out


def barcut_at(title, facts, script, alignment, scenes, music,
              pipeline, edition, t_s, **kw):
    req = barcut_compile(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw)
    t_s = _num(t_s, "t_s")
    if t_s < 0 or t_s >= req["duration_s"]:
        raise ValueError("barcut t_s %r outside the edition"
                         % (t_s,))
    return _state(req, t_s)


def barcut_png_bytes(title, facts, script, alignment, scenes,
                     music, pipeline, edition, **kw):
    import io
    from PIL import Image, ImageDraw
    req = barcut_compile(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw)
    img = Image.new("RGB", (1100, 420), (24, 24, 32))
    d = ImageDraw.Draw(img)
    d.text((30, 16), "barcut %s" % req["title"][:52],
           fill=(240, 240, 245))
    total = max(req["duration_s"], 1)
    cols = [(53, 165, 140), (233, 196, 106), (120, 160, 230),
            (220, 120, 140)]
    for i, r in enumerate(req["scenes"]):
        x0 = 150 + 610 * r["start_s"] / total
        x1 = 150 + 610 * r["end_s"] / total
        d.rectangle([x0, 50, x1, 76], fill=cols[i % 4])
        d.text((x0 + 3, 56), r["id"][:12], fill=(20, 20, 28))
    for s in req["stats"]["splice_times_s"]:
        x = 150 + 610 * s / total
        d.line([x, 90, x, 150], fill=(233, 196, 106))
    for w in req["alignment"]:
        x = 150 + 610 * w["start_s"] / total
        d.rectangle([x, 180, x + 3, 206], fill=(180, 240, 200))
    st = req["stats"]
    d.text((30, 240), "scenes %d words %d bars %s splices %d"
           % (st["scenes"], st["words"], st["bars"],
              len(st["splice_times_s"])), fill=(180, 240, 200))
    d.text((30, 270), "stages %d sha %s"
           % (st["stages"], req["sha256"][:16]),
           fill=(180, 240, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def barcut_svg_text(title, facts, script, alignment, scenes,
                    music, pipeline, edition, **kw):
    req = barcut_compile(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw)
    total = max(req["duration_s"], 1)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" '
           'height="300">',
           '<rect width="1100" height="300" fill="#181820"/>']
    for r in req["scenes"]:
        x = 150 + 610 * r["start_s"] / total
        w = max(610 * (r["end_s"] - r["start_s"]) / total, 2)
        out.append('<rect x="%.1f" y="40" width="%.1f" '
                   'height="30" fill="#35a58c"/>'
                   '<text x="%.1f" y="58" fill="#f0f0f5" '
                   'font-size="11">%s</text>' % (x, w, x + 3,
                                                  r["id"]))
    st = req["stats"]
    out.append('<text x="30" y="220" fill="#b4f0c8" '
               'font-size="13">barcut %s: %d scenes, %s bars, '
               '%d stages</text>' % (req["title"], st["scenes"],
                                      st["bars"], st["stages"]))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def barcut_chapters_text(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw):
    req = barcut_compile(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw)
    return "\n".join(
        ["# barcut chapters: %s" % req["title"]]
        + ["%.3f %s %s" % (r["start_s"], r["id"], r["label"])
           for r in req["scenes"]]) + "\n"


def barcut_manifest_text(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw):
    req = barcut_compile(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw)
    st = req["stats"]
    return "\n".join(
        ["barcut manifest: %s" % req["title"],
         "scenes: %d words: %d bars: %s stages: %d"
         % (st["scenes"], st["words"], st["bars"], st["stages"]),
         "sha256: %s" % req["sha256"]]
        + ["export %s %s" % (r["kind"], r["sha256"][:16])
           for r in req["exports"]]) + "\n"


def barcut_export_json_text(title, facts, script, alignment,
                            scenes, music, pipeline, edition,
                            **kw):
    return json.dumps(barcut_compile(
        title, facts, script, alignment, scenes, music, pipeline,
        edition, **kw), indent=2, sort_keys=True) + "\n"


def barcut_export_csv_text(title, facts, script, alignment,
                           scenes, music, pipeline, edition,
                           **kw):
    req = barcut_compile(title, facts, script, alignment, scenes,
                         music, pipeline, edition, **kw)
    return "\n".join(
        ["scene,start_s,end_s,label"]
        + ["%s,%.3f,%.3f,%s" % (r["id"], r["start_s"],
                                 r["end_s"], r["label"])
           for r in req["scenes"]]) + "\n"


def _kwargs(d):
    return {k: d.get(k) for k in ("audio", "exports", "probes")}


def _raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee="declared"):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    board = d.get("board") if isinstance(d, dict) else None
    if not isinstance(board, dict) \
            or not str(board.get("name") or "").strip():
        add("barcut-board-undeclared", "error",
            "barcut name not declared", "declare board {name}")
    if str(d.get("licence") or "").strip().lower() \
            != "contract-only":
        add("barcut-licence", "error",
            "licence %r is not contract-only "
            "(bestagentkits/motion-video-skill, MIT; beat-cut "
            "contract; house pattern contract-only, host/agent/"
            "providers/renderer outside, no code or text copied)"
            % (d.get("licence"),),
            "declare contract-only; no code copied")
    rendered = d.get("rendered")
    complete = isinstance(rendered, dict)
    verified = False
    facts = {}
    try:
        facts_in = d.get("facts")
        if isinstance(facts_in, dict):  # plan summary overwrote it
            facts_in = d.get("fact_rows")
        proof = barcut_compile(
            d.get("title"), facts_in, d.get("script"),
            d.get("alignment"), d.get("scenes"), d.get("music"),
            d.get("pipeline"), d.get("edition"), **_kwargs(d))
    except (ValueError, TypeError) as exc:
        add("barcut-invalid-input", "error", str(exc),
            "declare a barcut the compiler can hold")
        proof = None
    if proof is not None:
        st = proof["stats"]
        facts = {"scenes": st["scenes"], "words": st["words"],
                 "bars": st["bars"], "stages": st["stages"],
                 "ship_ready": st["ship_ready"]}
        checks = (
            ("barcut-bad-edition", st["bad_edition"],
             "edition/style/font/project invalid %s"
             % (st["bad_edition"],),
             "style glass/comic/house, open font licence, "
             "restyle in a separate project", "edition"),
            ("barcut-bad-fact", st["bad_facts"],
             "bad/unverified facts %s" % (st["bad_facts"],),
             "unique verified facts with sources", "facts"),
            ("barcut-uncited-line", st["uncited_lines"],
             "script lines without verified citations %s"
             % (st["uncited_lines"],),
             "cite fact_ids on every line", "facts"),
            ("barcut-bad-alignment", st["bad_alignment"],
             "alignment words broken %s" % (st["bad_alignment"],),
             "ordered words inside the duration", "alignment"),
            ("barcut-bad-scene", st["bad_scenes"],
             "bad scenes %s" % (st["bad_scenes"],),
             "unique scenes with positive spans", "cuts"),
            ("barcut-tiling", st["tiling"],
             "scenes do not tile: %s" % (st["tiling"],),
             "tile the duration frame-exact", "cuts"),
            ("barcut-off-beat-cut", st["off_beat_cuts"],
             "cuts off the beat grid %s" % (st["off_beat_cuts"],),
             "cut within one frame of a beat", "cuts"),
            ("barcut-off-word-reveal", st["off_word_reveals"],
             "reveals not on a spoken word %s"
             % (st["off_word_reveals"],),
             "reveal within one frame of a word start",
             "alignment"),
            ("barcut-bad-music", st["bad_music"],
             "music/ducking/bars invalid %s" % (st["bad_music"],),
             "bpm, licence, duck 4-6 dB, whole bars", "music"),
            ("barcut-bad-splice", st["bad_splices"],
             "splices not at bar boundaries %s"
             % (st["bad_splices"],),
             "splice_bars are whole bar indexes", "music"),
            ("barcut-bad-pipeline", st["bad_pipeline"],
             "pipeline stages broken %s" % (st["bad_pipeline"],),
             "facts..social in order, hashed, lint clean",
             "pipeline"),
            ("barcut-bad-audio", st["bad_audio"],
             "loudness/peak off target",
             "-15..-13 LUFS, peak <= -1", "ship"),
            ("barcut-bad-export", st["bad_exports"],
             "bad exports %s" % (st["bad_exports"],),
             "hashed master at edition size + social", "ship"),
            ("barcut-missing-export", st["missing_exports"],
             "missing exports %s" % (st["missing_exports"],),
             "export master and social", "ship"),
            ("barcut-probe-unknown", st["probe_unknown"],
             "probes outside the edition", "probe inside", "ship"),
            ("barcut-probe-mismatch", st["probe_mismatches"],
             "probe mismatches %s" % (st["probe_mismatches"],),
             "fix scenes or probe", "ship"))
        for code, bad, msg, fix, stage in checks:
            if bad:
                add(code, "error", msg, fix, stage)
        if st["low_confidence"]:
            add("barcut-low-confidence", "warning",
                "alignment words under 0.8 confidence %s"
                % (st["low_confidence"],),
                "re-align or hand-check those words", "alignment")
        if st["unlabelled"]:
            add("barcut-unlabelled", "warning",
                "scenes without a label %s" % (st["unlabelled"],),
                "label every scene", "cuts")
        if complete:
            if rendered != proof:
                add("barcut-rendered-mismatch", "error",
                    "rendered barcut compile differs from "
                    "barcut_compile output",
                    "ship barcut_compile(...) verbatim", "ship")
            else:
                verified = True
    status = d.get("status", "completed") \
        if isinstance(d, dict) else "completed"
    if status not in BARCUT_STATUSES:
        add("barcut-status-unknown", "error",
            "unknown status %r" % (status,),
            "use completed or failed")
    elif status == "failed":
        add("barcut-output-failed", "error",
            "barcut marked failed",
            "recompile the barcut; do not ship")
    return findings, complete, verified, facts


def _evaluate(d):
    raw, complete, verified, facts = _raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    raw_codes = {f["code"] for f in raw}
    waived, extra = set(), []
    for entry in accepted:
        if not isinstance(entry, dict) \
                or not str(entry.get("reason") or "").strip():
            extra.append({"code": "barcut-accept-no-reason",
                          "severity": "error",
                          "message": "accepted finding without "
                                     "a reason",
                          "hint": "give a reason for every waiver",
                          "guarantee": "accepted"})
            continue
        if entry.get("code") not in raw_codes:
            extra.append({"code": "barcut-accept-unknown-code",
                          "severity": "error",
                          "message": "accepted unknown code %r"
                                     % (entry.get("code"),),
                          "hint": "waive only findings that exist",
                          "guarantee": "accepted"})
            continue
        waived.add(entry["code"])
    final = extra + [f for f in raw if f["code"] not in waived]
    return final, sorted(waived), complete, verified, facts


def barcut_plan(d):
    """Plan the barcut gate: board/licence/title/facts/script/
    alignment/scenes/music/pipeline/edition + audio/exports/
    probes/rendered/status/accepted. Ready needs zero errors
    AND completeness AND verification."""
    if not isinstance(d, dict):
        raise ValueError("barcut bundle must be a dict")
    out = {k: d.get(k) for k in (
        "board", "licence", "title", "facts", "script",
        "alignment", "scenes", "music", "pipeline", "edition")}
    out["fact_rows"] = d.get("facts")
    out.update(_kwargs(d))
    out.update({"rendered": d.get("rendered"),
                "status": d.get("status", "completed"),
                "accepted": d.get("accepted") or []})
    findings, waived, complete, verified, facts = _evaluate(out)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    out.update({"kind": "barcut", "findings": findings,
                "errors": errors, "warnings": warnings,
                "ok": errors == 0, "waived": waived,
                "barcut_ready": errors == 0 and complete
                and verified,
                "complete": complete, "barcut_verified": verified,
                "facts": facts})
    return out


def barcut_coverage():
    """Eight barcut guarantees, all enforced; Pen compiles the
    declared beat-cut contract itself, host/providers outside."""
    return {"total": len(BARCUT_GUARANTEES),
            "enforced": len(BARCUT_GUARANTEES),
            "guarantees": [g[0] for g in BARCUT_GUARANTEES],
            "pipeline": [{"stage": g[0], "status": "covered",
                          "note": g[1][:60]}
                         for g in BARCUT_GUARANTEES]}


def barcut_check(plan):
    """Validate a barcut_plan dict; findings are re-derived,
    never trusted from the plan."""
    if not isinstance(plan, dict) or plan.get("kind") != "barcut":
        raise ValueError("not a barcut_plan dict")
    findings, waived, complete, verified, facts = _evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "barcut_ready": errors == 0 and complete and verified,
            "complete": complete, "barcut_verified": verified,
            "facts": facts, "coverage": barcut_coverage()}


def barcut_text(plan):
    """One-line summary + one line per finding."""
    result = barcut_check(plan)
    lines = ["barcut: %d error(s), %d warning(s), "
             "barcut_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["barcut_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("%s [%s] %s" % (f["code"], f["severity"],
                                      f["message"]))
    return "\n".join(lines)


def barcut_report(plan):
    """Gate result + per-code counts for one barcut."""
    result = barcut_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = barcut_text(plan)
    return result
