"""Demo: film_audio — music bed, whoosh, impact, mix to wav.

Run:  python3 demo_film_audio.py
Out:  film_demo_out/audio_demo.wav (6 s, 44.1 kHz mono).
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
