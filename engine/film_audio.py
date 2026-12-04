"""Living Pen — film_audio: procedural sound design for local films.

No recordings, no paid libraries, no network: every sound is
synthesised from NumPy, on the beat grid.

- ``beat_grid`` — beat times for a BPM over a duration (the pure
  path; ``beat_sync.track_beats`` can replace it when a real wav is
  analysed — see ``analyse_reference``).
- ``music_bed`` — a gentle arpeggio bed: sine + triangle partials,
  one note per beat, a soft attack and a decay that never overlaps
  the next beat harshly. Deterministic for a given (bpm, root, seed).
- ``whoosh`` — filtered-noise sweep (a pass-by), ``impact`` — a low
  sine thump plus a noise burst (a landing / title hit).
- ``mix_plan`` / ``mix_tracks`` — voice / music / SFX levels in dB,
  summed and normalised without clipping.
- ``write_wav`` / ``ffmpeg_mux_command`` — write the mix to wav and
  build the ffmpeg command that muxes it over a silent video.

All audio is float64 mono in [-1, 1] at the given sample rate until
it is written out.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.io import wavfile

__all__ = [
    "beat_grid",
    "analyse_reference",
    "music_bed",
    "whoosh",
    "impact",
    "mix_plan",
    "mix_tracks",
    "write_wav",
    "ffmpeg_mux_command",
    "db_to_gain",
]

# A gentle pentatonic ladder above the root (semitone offsets).
_ARPEGGIO_STEPS = (0, 3, 5, 7, 10, 12, 10, 7)


def db_to_gain(db):
    """Decibels to a linear gain."""
    return 10.0 ** (float(db) / 20.0)


def beat_grid(bpm, duration, offset=0.0):
    """Beat times (seconds) for *bpm* over *duration*, first at *offset*.

    Deterministic: beats land exactly on ``offset + k * 60 / bpm``.
    """
    if float(bpm) <= 0 or float(duration) <= 0:
        raise ValueError("bpm and duration must be positive")
    period = 60.0 / float(bpm)
    times = []
    t = float(offset)
    while t < float(duration):
        times.append(round(t, 6))
        t += period
    return times


def analyse_reference(wav_path):
    """Analyse a reference wav with ``beat_sync`` (pure path first).

    Returns ``{"bpm": ..., "beats": [...], "backend": ...}``. Used
    when the music bed should follow a real recording's tempo instead
    of a chosen BPM. Falls back to a 100 BPM grid if the file cannot
    be analysed.
    """
    from beat_sync import analyze_wav

    try:
        result = analyze_wav(wav_path)
        return {"bpm": float(result.get("tempo_bpm", 100.0)),
                "beats": [float(b) for b in result.get("beats", [])],
                "backend": result.get("backend", "pure")}
    except Exception:  # noqa: BLE001 - analysis is best-effort
        return {"bpm": 100.0, "beats": beat_grid(100.0, 10.0),
                "backend": "fallback"}


def _note_freq(root_hz, semitones):
    return float(root_hz) * (2.0 ** (float(semitones) / 12.0))


def _pluck(freq, n, sr, decay=3.0):
    """One soft plucked note: sine + a quiet triangle-ish 2nd partial."""
    t = np.arange(n, dtype=np.float64) / sr
    env = np.exp(-decay * t / (n / sr)) * np.minimum(1.0, t * 200.0)
    sine = np.sin(2 * np.pi * freq * t)
    tri = 2.0 * np.abs(2.0 * (freq * t % 1.0) - 1.0) - 1.0
    return (sine + 0.25 * tri) * env


def music_bed(bpm=100.0, duration=6.0, sr=44100, root_hz=220.0,
              seed=7, level=0.5):
    """A procedural music bed: an arpeggio on the beat grid.

    One note per beat, cycling the pentatonic ladder; every fourth
    beat the root returns an octave lower as a soft bass. Returns a
    float64 mono array in [-1, 1]. Deterministic for fixed arguments.
    """
    sr = int(sr)
    n = int(float(duration) * sr)
    y = np.zeros(n, dtype=np.float64)
    beats = beat_grid(bpm, duration)
    period = 60.0 / float(bpm)
    note_len = int(period * sr)
    rng = np.random.default_rng(int(seed))
    # A fixed, gentle variation of the ladder order (seeded, repeatable).
    order = list(_ARPEGGIO_STEPS)
    rng.shuffle(order)
    for i, bt in enumerate(beats):
        start = int(bt * sr)
        if start >= n:
            break
        step = order[i % len(order)]
        note = _pluck(_note_freq(root_hz, step),
                      min(note_len, n - start), sr)
        y[start:start + len(note)] += note * 0.55
        if i % 4 == 0:
            bass = _pluck(_note_freq(root_hz, -12),
                          min(note_len * 2, n - start), sr, decay=1.5)
            y[start:start + len(bass)] += bass * 0.45
    peak = np.max(np.abs(y)) if n else 0.0
    if peak > 0:
        y = y / peak * float(level)
    return y


def whoosh(duration=0.6, sr=44100, seed=11, level=0.6):
    """A soft whoosh: band-limited noise sweeping up then down."""
    sr = int(sr)
    n = max(1, int(float(duration) * sr))
    rng = np.random.default_rng(int(seed))
    noise = rng.standard_normal(n)
    # Simple one-pole low-pass whose cutoff rises then falls.
    t = np.arange(n) / sr
    cutoff = 400.0 + 2400.0 * np.sin(np.pi * t / float(duration))
    alpha = np.clip(cutoff / sr, 0.001, 0.5)
    out = np.zeros(n, dtype=np.float64)
    prev = 0.0
    for i in range(n):
        prev += alpha[i] * (noise[i] - prev)
        out[i] = prev
    env = np.sin(np.pi * t / float(duration)) ** 1.5
    out *= env
    peak = np.max(np.abs(out))
    if peak > 0:
        out = out / peak * float(level)
    return out


def impact(duration=0.5, sr=44100, freq=70.0, level=0.8):
    """A soft impact: a low sine thump plus a short noise burst."""
    sr = int(sr)
    n = max(1, int(float(duration) * sr))
    t = np.arange(n, dtype=np.float64) / sr
    thump = np.sin(2 * np.pi * float(freq) * t) * np.exp(-9.0 * t)
    rng = np.random.default_rng(3)
    burst = rng.standard_normal(n) * np.exp(-28.0 * t)
    y = thump + 0.3 * burst
    peak = np.max(np.abs(y))
    if peak > 0:
        y = y / peak * float(level)
    return y


def mix_plan(voice_db=-12.0, music_db=-18.0, sfx_db=-15.0):
    """Mix levels: voice sits above music, SFX between them.

    Returns ``{"voice": gain, "music": gain, "sfx": gain}`` in linear
    gains, plus the dB values for the report.
    """
    return {
        "voice_db": float(voice_db),
        "music_db": float(music_db),
        "sfx_db": float(sfx_db),
        "voice": db_to_gain(voice_db),
        "music": db_to_gain(music_db),
        "sfx": db_to_gain(sfx_db),
    }


def mix_tracks(tracks, plan=None, sr=44100, normalise_to=0.89):
    """Sum named tracks (``{"music": y, "sfx": y, ...}``) at plan gains.

    Tracks are placed at their own start offsets of 0 unless given as
    ``(array, start_seconds)`` tuples. The mix is normalised to
    *normalise_to* peak so it never clips. Returns float64 mono.
    """
    plan = plan or mix_plan()
    length = 0
    prepared = []
    for name, value in tracks.items():
        if isinstance(value, tuple):
            y, start = value
        else:
            y, start = value, 0.0
        y = np.asarray(y, dtype=np.float64)
        gain = plan.get(name, 1.0)
        start_n = int(float(start) * int(sr))
        prepared.append((y * float(gain), start_n))
        length = max(length, start_n + len(y))
    mix = np.zeros(max(length, 1), dtype=np.float64)
    for y, start_n in prepared:
        mix[start_n:start_n + len(y)] += y
    peak = np.max(np.abs(mix)) if len(mix) else 0.0
    if peak > float(normalise_to) > 0:
        mix = mix / peak * float(normalise_to)
    return np.clip(mix, -1.0, 1.0)


def write_wav(path, y, sr=44100):
    """Write a float64 mono array to a 16-bit PCM wav file."""
    sr = int(sr)
    pcm = np.clip(np.asarray(y, dtype=np.float64), -1.0, 1.0)
    pcm16 = (pcm * 32767.0).astype(np.int16)
    wavfile.write(str(path), sr, pcm16)
    return str(path)


def ffmpeg_mux_command(video_path, audio_path, output_path,
                       shortest=True):
    """Build the ffmpeg command that muxes audio over a video.

    H.264 video is copied (no re-encode), audio is AAC; ``-shortest``
    trims the output to the shorter stream. Returns the argv list.
    """
    cmd = ["ffmpeg", "-y", "-i", str(video_path), "-i", str(audio_path),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart"]
    if shortest:
        cmd.append("-shortest")
    cmd.append(str(output_path))
    return cmd
