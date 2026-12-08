"""Demo: film_audio — music bed, whoosh, impact, mix to wav.

Run:  python3 demo_film_audio.py
Out:  film_demo_out/audio_demo.wav (6 s, 44.1 kHz mono)
     + film_demo_out/align_proof.json (waveform alignment ±6 s,
       word times shifted onto the delayed track, lead-in plan).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_audio import (beat_grid, impact, mix_plan, mix_tracks,
                        music_bed, whoosh, write_wav)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    sr = 44100
    beats = beat_grid(100.0, 6.0)
    print("beats:", beats)
    bed = music_bed(bpm=100.0, duration=6.0, sr=sr)
    sw = whoosh(duration=0.6, sr=sr)
    hit = impact(duration=0.5, sr=sr)
    plan = mix_plan(voice_db=-12.0, music_db=-18.0, sfx_db=-15.0)
    # One SFX track: whoosh at 2.0 s, impact at 5.5 s.
    sfx_track = np.zeros(int(6.0 * sr), dtype=np.float64)
    sfx_track[int(2.0 * sr):int(2.0 * sr) + len(sw)] += sw
    sfx_track[int(5.5 * sr):int(5.5 * sr) + len(hit)] += hit
    mix = mix_tracks({"music": (bed, 0.0), "sfx": (sfx_track, 0.0)},
                     plan, sr=sr)
    print("mix peak:", float(np.max(np.abs(mix))), "len:", len(mix))
    out = os.path.join(OUT_DIR, "audio_demo.wav")
    write_wav(out, mix, sr)
    print("wrote", out)
    # v4: محاذاة الموجة ±6 ث (نموذج karaoke-studio) — مرجع دفعات ضجيج
    # في أزمنة غير دورية، ونسخة متأخرة 2.5 ث تحاكي صوت فيديو متأخر،
    # وكلمات عربية تُنقَل إلى خط زمن الهدف مع خطة ملء المقدمة.
    from beat_sync import align_lyrics_to_audio, plan_segment_durations

    rng = np.random.default_rng(7)
    burst_times = [0.4, 1.3, 2.1, 3.6, 4.4, 5.5]
    ref = np.zeros(int(6.0 * sr))
    for t0 in burst_times:
        i0 = int(t0 * sr)
        ln = int(0.08 * sr)
        ref[i0:i0 + ln] += rng.standard_normal(ln)
    delay_s = 2.5
    tgt = np.zeros(int(8.5 * sr))
    tgt[int(delay_s * sr):int(delay_s * sr) + len(ref)] = ref
    words = [{"word": w, "start": t0, "end": round(t0 + 0.3, 4)}
             for w, t0 in zip(["وحبك", "قد", "عنيا", "يا", "حبيبي", "يا"],
                              burst_times)]
    import json

    proof = align_lyrics_to_audio(words, ref, tgt, sr)
    proof_path = os.path.join(OUT_DIR, "align_proof.json")
    with open(proof_path, "w", encoding="utf-8") as fh:
        json.dump(proof, fh, ensure_ascii=False, indent=1)
    print("alignment:", proof["alignment"])
    print("words:", proof["words"])
    print("lead_in:", proof["lead_in"], "verdict:", proof["verdict"])
    print("wrote", proof_path)
    # v5: نموذج مدة المقطع (eian-riso-broll) — نفس خطة الديمو في beat_sync.
    segments = [
        {"text": "وحبك قد عنيا", "start": 0.4, "end": 2.9},
        {"text": "يا حبيبي يا"},
        {"text": "من أولها", "start": 3.0, "end": 4.5},
        {"start": 5.0, "end": 5.0},
    ]
    plan = plan_segment_durations(segments)
    plan_path = os.path.join(OUT_DIR, "duration_proof.json")
    with open(plan_path, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=1)
    print("duration plan:", plan["total_s"], "s,",
          plan["srt"], "srt,", plan["estimated"], "estimated,",
          len(plan["unplanned"]), "unplanned")
    print("wrote", plan_path)
    # v6: خريطة توقيت موسيقية (نموذج beatframe) — نفس خطة الديمو في
    # beat_sync: كاشف AMV على نقرات 120 BPM، ثم تسميات موسيقية.
    from beat_sync import (build_timing_map, detect_beats_wav,
                           generate_click_track, load_wav,
                           timing_map_report)

    clicks = os.path.join(OUT_DIR, "clicks_120bpm.wav")
    generate_click_track(clicks, bpm=120.0, seconds=8.0)
    det = detect_beats_wav(clicks)
    y_c, sr_c = load_wav(clicks)
    lines = [{"text": "وحبك قد عنيا", "start": 0.4, "end": 2.9},
             {"text": "يا حبيبي يا", "start": 3.0, "end": 4.5},
             {"text": "من أولها", "start": 4.6, "end": 6.0}]
    tmap = build_timing_map(det, lyric_lines=lines, y=y_c, sr=sr_c)
    labels = ["L1", "L2+1beat", "bar:2", "bar:1+2beats", "end-2bars", "end"]
    if tmap["hits"]["impact"]:
        labels.insert(2, "hit:1")
        labels.insert(3, "hit:1-0.25s")
    if any(s["name"] == "drop" for s in tmap["sections"]):
        labels.insert(3, "section:drop")
    report = timing_map_report(tmap, labels=labels)
    tmap_path = os.path.join(OUT_DIR, "timing_map_proof.json")
    with open(tmap_path, "w", encoding="utf-8") as fh:
        json.dump({"timing_map": tmap, "report": report}, fh,
                  ensure_ascii=False, indent=1)
    print("timing map:", report["tempo_bpm"], "BPM,",
          report["n_beats"], "beats,", report["n_bars"], "bars,",
          report["n_hits"], "hits,", report["n_lines"], "lines,",
          "resolved:", report["resolved"])
    print("wrote", tmap_path)
    # v7: تحليل مرجع حقيقي (audit 2026-12-08 run 6/6) — analyse_reference
    # كان public API بلا مستدعٍ ولا اختبار. يحلّل ملف wav الاختبار
    # الخاص بالمحرك، ويسقط إلى شبكة 100 BPM عند غياب الملف.
    from film_audio import analyse_reference
    ref_wav = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "audio_descriptors_test.wav")
    ref = analyse_reference(ref_wav)
    missing = analyse_reference(os.path.join(OUT_DIR, "no-such.wav"))
    ref_path = os.path.join(OUT_DIR, "reference_analysis_proof.json")
    with open(ref_path, "w", encoding="utf-8") as fh:
        json.dump({"reference": ref, "missing_file": missing},
                  fh, ensure_ascii=False, indent=1)
    print("reference:", ref["bpm"], "BPM,", len(ref["beats"]),
          "beats, backend", ref["backend"], "| missing file ->",
          missing["backend"], missing["bpm"], "BPM")
    print("wrote", ref_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
