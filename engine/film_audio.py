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

v2 (measurement / verification follow-ups from the studied film skills):
- voice normalise -16 LKFS / -2 dBTP (ITU-R BS.1770-4, Independent),
  muffled-voice diagnosis (L-R phase + 3 kHz+ spectrum) + EQ recipe,
  music-bed envelope (full on B-roll, -14 dB under speech), SFX cue
  tables (film volume <= 0.35, ~12 dB under voice, <= 1 cue/frame),
  voice pre-trim + EDL cuts.json, scratch-voice-first timing, and
  two-pass loudnorm with the -14 LUFS master (the -15 LUFS talkcraft
  variant is a named constant, not the default).

All audio is float64 mono in [-1, 1] at the given sample rate until
it is written out.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

__all__ = [
    "beat_grid",
    "subdivision_grid",
    "snap_to_subdivision",
    "analyse_reference",
    "music_bed",
    "whoosh",
    "impact",
    "mix_plan",
    "mix_tracks",
    "write_wav",
    "ffmpeg_mux_command",
    "db_to_gain",
    # v2: voice / bed / SFX / trim / loudnorm follow-ups.
    "voice_normalise_params",
    "voice_normalise_command",
    "diagnose_muffled",
    "muffled_eq_recipe",
    "apply_muffled_eq",
    "bed_envelope",
    "apply_bed_envelope",
    "sfx_cue_table",
    "check_sfx_cues",
    "sfx_level_for_voice",
    "snap_to_frame",
    "voice_pre_trim",
    "cuts_json",
    "scratch_voice_plan",
    "loudnorm_measure_command",
    "loudnorm_apply_command",
    "VOICE_LKFS",
    "VOICE_DBTP",
    "MASTER_LUFS",
    "TALKCRAFT_MASTER_LUFS",
    "MASTER_TP_DB",
    "MASTER_LRA",
    "MUFFLED_HF_BELOW_DB",
    "MUFFLED_EQ_RECIPE",
    "BED_FULL_LUFS",
    "BED_UNDER_SPEECH_DB",
    "BED_RISE_S",
    "BED_RISE_LEAD_S",
    "BED_FALL_S",
    "SFX_FILM_VOLUME_MAX",
    "SFX_UNDER_VOICE_DB",
    "SFX_MAX_CUES_PER_FRAME",
    "SFX_GENRES",
    "LONG_PAUSE_COMPRESS_S",
    "LONG_PAUSE_KEEP_S",
    "TRIM_HEAD_S",
    "TRIM_TAIL_S",
]

# --- v2 numbers -----------------------------------------------------------
# Voice normalise (Resolve "Normalize Audio Level", last build step):
# mode ITU-R BS.1770-4, target -2.0 dBTP, target loudness -16 LKFS,
# set level Independent.
VOICE_LKFS = -16.0
VOICE_DBTP = -2.0
# Delivery master: two-pass loudnorm, -14 LUFS / TP -1.5 / LRA 11.
MASTER_LUFS = -14.0
MASTER_TP_DB = -1.5
MASTER_LRA = 11
# Talkcraft's delivery-master variant for narration films: -15 LUFS.
# Recorded as a named constant, NOT the default.
TALKCRAFT_MASTER_LUFS = -15.0
# Muffled-voice diagnosis: a clean voice has its 3 kHz+ band roughly
# 10-15 dB below the total; the measured muffled case was ~22 dB below.
MUFFLED_HF_FLOOR_HZ = 3000.0
MUFFLED_HF_BELOW_DB = 18.0
MUFFLED_LOW_HZ = 300.0
# EQ recipe for a muffled voice (by hand; EQ is not scriptable in
# Resolve): high-pass 80 Hz; -3 dB at 250 Hz Q 1.2; +3 dB at 3.5 kHz
# Q 1; +2 dB high shelf at 10 kHz.
MUFFLED_EQ_RECIPE = {
    "highpass_hz": 80,
    "low_cut": {"freq_hz": 250, "gain_db": -3, "q": 1.2},
    "presence": {"freq_hz": 3500, "gain_db": 3, "q": 1.0},
    "air_shelf": {"freq_hz": 10000, "gain_db": 2},
}
# Music-bed envelope: full on B-roll (-16 LUFS), -14 dB under speech;
# rise 1.2 s starting ~0.9 s before the B-roll; fall 1.0 s ending as
# the next sentence starts.
BED_FULL_LUFS = -16.0
BED_UNDER_SPEECH_DB = -14.0
BED_RISE_S = 1.2
BED_RISE_LEAD_S = 0.9
BED_FALL_S = 1.0
# SFX discipline: film volume <= 0.35, ~12 dB under voice, at most
# one cue per frame.
SFX_FILM_VOLUME_MAX = 0.35
SFX_UNDER_VOICE_DB = -12.0
SFX_MAX_CUES_PER_FRAME = 1
SFX_GENRES = ("whoosh", "impact", "riser", "sparkle", "transition")
# Voice pre-trim: pauses >= 0.7 s compressed to 0.35 s; head 0.25 s,
# tail 0.5 s trimmed.
LONG_PAUSE_COMPRESS_S = 0.7
LONG_PAUSE_KEEP_S = 0.35
TRIM_HEAD_S = 0.25
TRIM_TAIL_S = 0.5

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


def subdivision_grid(bpm, duration, offset=0.0, per_beat=4):
    """Sub-beat grid times: major moves on beats, secondary on subdivisions.

    Audio-first model (studied 2026-12-05, jack-reson8/pro-motion,
    MIT — model only, implemented from scratch): every major move
    lands on a mapped music event; secondary moves land on 8ths /
    16ths, i.e. ``offset + k * 60 / bpm / per_beat``. ``per_beat=2``
    gives 8ths, ``per_beat=4`` gives 16ths. Deterministic.
    """
    if int(per_beat) < 1:
        raise ValueError("per_beat must be >= 1")
    if float(bpm) <= 0 or float(duration) <= 0:
        raise ValueError("bpm and duration must be positive")
    step = 60.0 / float(bpm) / int(per_beat)
    times = []
    t = float(offset)
    while t < float(duration):
        times.append(round(t, 6))
        t += step
    return times


def snap_to_subdivision(t, bpm, offset=0.0, per_beat=4):
    """Snap time *t* to the nearest subdivision-grid point (>= offset)."""
    if int(per_beat) < 1 or float(bpm) <= 0:
        raise ValueError("bpm must be positive and per_beat >= 1")
    step = 60.0 / float(bpm) / int(per_beat)
    k = max(0, round((float(t) - float(offset)) / step))
    return round(float(offset) + k * step, 6)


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


# ------------------------------------------------------------------ v2
# Voice / bed / SFX / trim / loudnorm follow-ups. Own implementation
# from the published numbers/rules; no code copied from the studied repos.

def voice_normalise_params():
    """Voice normalise, always as the last build step.

    Mode ITU-R BS.1770-4, target level -2.0 dBTP, target loudness
    -16 LKFS, set level Independent.
    """
    return {"standard": "ITU-R BS.1770-4",
            "target_lkfs": VOICE_LKFS,
            "target_dbtp": VOICE_DBTP,
            "mode": "Independent"}


def voice_normalise_command(input_path, output_path):
    """ffmpeg command that normalises a voice track to -16 LKFS / -2 dBTP."""
    return ["ffmpeg", "-y", "-i", str(input_path), "-af",
            f"loudnorm=I={VOICE_LKFS}:TP={VOICE_DBTP}:LRA={MASTER_LRA}",
            "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
            str(output_path)]


def _band_energy(freqs, power, lo, hi):
    mask = (freqs >= lo) & (freqs < hi)
    return float(np.sum(power[mask])) if np.any(mask) else 0.0


def diagnose_muffled(y, sr):
    """Diagnose a "muffled / underwater" voice before touching anything.

    ``y`` is mono (1D) or stereo (``(n, 2)``) float audio.
    (1) Phase check: are L and R identical (true dual mono)? Compute
    L-R — if two different mics are summed (camera mic + lav), comb
    filtering causes exactly this sound: use one channel only.
    (2) Spectrum: band levels of a talking section — below 300 Hz,
    around 1 kHz, above 3 kHz, above 6 kHz. A clean voice has its
    3 kHz+ band roughly 10-15 dB below the total; the measured
    muffled case was ~22 dB below with most energy under 300 Hz.

    Returns ``{dual_mono, two_mic_suspect, lr_correlation,
    hf_below_db, low_share, muffled, reasons}``.
    """
    y = np.asarray(y, dtype=np.float64)
    mono = y.mean(axis=1) if y.ndim > 1 else y
    reasons = []
    dual_mono = None
    two_mic_suspect = None
    lr_corr = None
    if y.ndim > 1 and y.shape[1] >= 2:
        left, right = y[:, 0], y[:, 1]
        lr = left - right
        lr_rms = float(np.sqrt(np.mean(lr ** 2)))
        l_rms = float(np.sqrt(np.mean(left ** 2)))
        dual_mono = lr_rms < 0.02 * max(l_rms, 1e-12)
        if dual_mono:
            reasons.append("L and R are identical (true dual mono)")
        elif l_rms > 1e-9 and float(np.sqrt(np.mean(right ** 2))) > 1e-9:
            two_mic_suspect = True
            reasons.append("L and R differ — possible two-mic sum "
                           "(camera mic + lav): comb filtering; "
                           "use one channel only")
        else:
            two_mic_suspect = False
        if np.std(left) > 0 and np.std(right) > 0:
            lr_corr = round(float(np.corrcoef(left, right)[0, 1]), 4)
    # Spectrum of the mono mix.
    n = len(mono)
    if n == 0:
        return {"dual_mono": dual_mono, "two_mic_suspect": two_mic_suspect,
                "lr_correlation": lr_corr, "hf_below_db": float("inf"),
                "low_share": 0.0, "muffled": True,
                "reasons": reasons + ["empty audio"]}
    spec = np.fft.rfft(mono * np.hanning(n))
    power = np.abs(spec) ** 2
    freqs = np.fft.rfftfreq(n, d=1.0 / float(sr))
    total = float(np.sum(power))
    hf = _band_energy(freqs, power, MUFFLED_HF_FLOOR_HZ, float("inf"))
    low = _band_energy(freqs, power, 0.0, MUFFLED_LOW_HZ)
    if total <= 0 or hf <= 0:
        hf_below = float("inf")
    else:
        hf_below = 10.0 * math.log10(total / hf)
    low_share = low / total if total > 0 else 0.0
    muffled = hf_below > MUFFLED_HF_BELOW_DB
    if muffled:
        reasons.append(f"3 kHz+ band is {hf_below:.1f} dB below the total "
                       f"(clean is 10-15 dB) — mic covered or badly placed")
    return {"dual_mono": dual_mono, "two_mic_suspect": two_mic_suspect,
            "lr_correlation": lr_corr,
            "hf_below_db": round(hf_below, 2) if hf_below != float("inf")
            else float("inf"),
            "low_share": round(low_share, 4),
            "muffled": bool(muffled), "reasons": reasons}


def muffled_eq_recipe():
    """The EQ recipe for a muffled voice (a copy of the constant)."""
    import copy
    return copy.deepcopy(MUFFLED_EQ_RECIPE)


def _rbj_peaking(freq, gain_db, q, sr):
    """RBJ peaking-filter biquad coefficients (b, a)."""
    a_gain = 10.0 ** (float(gain_db) / 40.0)
    w0 = 2.0 * math.pi * float(freq) / float(sr)
    alpha = math.sin(w0) / (2.0 * float(q))
    cos_w0 = math.cos(w0)
    b0 = 1.0 + alpha * a_gain
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a_gain
    a0 = 1.0 + alpha / a_gain
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a_gain
    return (np.array([b0, b1, b2]) / a0,
            np.array([a0, a1, a2]) / a0)


def _first_order_high_shelf(freq, gain_db, sr):
    """First-order high shelf (bilinear transform of the analog
    prototype ``(1 + A s/w0) / (1 + s/w0)``): gain 1 at low
    frequencies, ``A`` at high frequencies, ``A`` = 10**(dB/20)."""
    a_gain = 10.0 ** (float(gain_db) / 20.0)
    k = math.tan(math.pi * float(freq) / float(sr))
    # s = (2/T)(1-z^-1)/(1+z^-1); with T = 1: H(z) =
    # ((1 + A k) + (A k - 1) z^-1) / ((1 + k) + (k - 1) z^-1).
    b = np.array([1.0 + a_gain * k, a_gain * k - 1.0]) / (1.0 + k)
    a = np.array([1.0, (k - 1.0) / (1.0 + k)])
    return b, a


def apply_muffled_eq(y, sr):
    """Apply the muffled-voice EQ recipe to mono audio.

    High-pass 80 Hz, -3 dB at 250 Hz (Q 1.2), +3 dB at 3.5 kHz
    (Q 1), +2 dB high shelf at 10 kHz. Returns a float64 array of
    the same length. Deterministic.
    """
    y = np.asarray(y, dtype=np.float64)
    recipe = MUFFLED_EQ_RECIPE
    sos_b, sos_a = butter(2, recipe["highpass_hz"], btype="highpass",
                          fs=float(sr))
    out = lfilter(sos_b, sos_a, y)
    for key in ("low_cut", "presence"):
        band = recipe[key]
        b, a = _rbj_peaking(band["freq_hz"], band["gain_db"],
                            band["q"], sr)
        out = lfilter(b, a, out)
    shelf = recipe["air_shelf"]
    b, a = _first_order_high_shelf(shelf["freq_hz"], shelf["gain_db"], sr)
    out = lfilter(b, a, out)
    return out


def bed_envelope(speech_windows, broll_windows, duration_s, sr=44100):
    """Music-bed gain envelope: full on B-roll, -14 dB under speech.

    ``speech_windows`` / ``broll_windows`` are ``[(start_s, end_s)]``.
    Full level is 1.0 (the bed itself is normalised to -16 LUFS);
    under speech the gain is -14 dB (~0.20). The rise takes 1.2 s
    starting ~0.9 s before the B-roll; the fall takes 1.0 s ending
    as the next sentence starts. Returns a float64 array.
    """
    sr = int(sr)
    n = max(1, int(float(duration_s) * sr))
    speech_gain = db_to_gain(BED_UNDER_SPEECH_DB)
    env = np.full(n, speech_gain, dtype=np.float64)
    speech_starts = sorted(s for s, _ in speech_windows)
    for bs, be in sorted(broll_windows):
        bs, be = float(bs), float(be)
        rise_start = bs - BED_RISE_LEAD_S
        rise_end = rise_start + BED_RISE_S
        i0 = max(0, int(rise_start * sr))
        i1 = min(n, int(rise_end * sr))
        if i1 > i0:
            env[i0:i1] = np.linspace(speech_gain, 1.0, i1 - i0,
                                     endpoint=False)
        j0 = max(0, int(rise_end * sr))
        j1 = min(n, int(be * sr))
        if j1 > j0:
            env[j0:j1] = 1.0
        nxt = [s for s in speech_starts if s >= be]
        fall_end = nxt[0] if nxt else be + BED_FALL_S
        fall_start = fall_end - BED_FALL_S
        k0 = max(0, int(fall_start * sr))
        k1 = min(n, int(fall_end * sr))
        if k1 > k0:
            env[k0:k1] = np.linspace(1.0, speech_gain, k1 - k0,
                                     endpoint=False)
    return np.clip(env, 0.0, 1.0)


def apply_bed_envelope(bed, envelope):
    """Apply a bed envelope to a music bed (same length, or truncated
    to the shorter of the two)."""
    bed = np.asarray(bed, dtype=np.float64)
    env = np.asarray(envelope, dtype=np.float64)
    n = min(len(bed), len(env))
    return bed[:n] * env[:n]


def sfx_cue_table(cues, fps=30):
    """Validate an SFX cue table: ``[{t, name, vol, ...}]``.

    Film rules: volume <= 0.35, at most one cue per frame, SFX ~12 dB
    under voice. Returns ``{cues, violations}``; violations are
    ``{cue, rule, message}`` dicts (the cues themselves are kept
    as given, so the caller can fix them).
    """
    violations = []
    seen_frames = {}
    out = []
    for cue in cues:
        c = dict(cue)
        vol = float(c.get("vol", 0.0))
        if vol > SFX_FILM_VOLUME_MAX:
            violations.append({"cue": c.get("name"),
                               "rule": "sfx_too_loud",
                               "message": f"volume {vol} exceeds the film "
                                          f"max {SFX_FILM_VOLUME_MAX}"})
        frame = int(float(c.get("t", 0.0)) * fps)
        if frame in seen_frames:
            violations.append({"cue": c.get("name"),
                               "rule": "sfx_too_dense",
                               "message": f"second cue in frame {frame} "
                                          f"(first: {seen_frames[frame]!r})"})
        else:
            seen_frames[frame] = c.get("name")
        out.append(c)
    return {"cues": out, "violations": violations}


def check_sfx_cues(cues, fps=30):
    """Just the violations of an SFX cue table (see :func:`sfx_cue_table`)."""
    return sfx_cue_table(cues, fps=fps)["violations"]


def sfx_level_for_voice(voice_db):
    """SFX level ~12 dB under the voice, in dB."""
    return float(voice_db) + SFX_UNDER_VOICE_DB


def snap_to_frame(t, fps=30):
    """Snap a time to the frame grid (cut points snap to frames)."""
    return round(float(t) * fps) / float(fps)


def voice_pre_trim(duration_s, remove_ranges=(), long_pauses=(),
                   head_s=TRIM_HEAD_S, tail_s=TRIM_TAIL_S, fps=30):
    """Voice pre-trim plan, before word timestamps (order is load-bearing).

    ``remove_ranges``: ``[(start, end)]`` filler / stutter / repeat
    segments to cut entirely (script is ground truth — only cut
    inserted segments NOT in the script). ``long_pauses``: pauses
    >= 0.7 s, compressed to 0.35 s (keeps the quietest real room-tone
    window, never digital zero). Head 0.25 s / tail 0.5 s trimmed.
    Cut points snap to the frame grid. Returns ``{kept, new_duration,
    removed_s, head_s, tail_s}`` where ``kept`` is ``[(source_start,
    source_end, new_start), ...]`` — the source -> new timeline map.
    """
    start = snap_to_frame(head_s, fps)
    end = snap_to_frame(float(duration_s) - tail_s, fps)
    if end <= start:
        return {"kept": [], "new_duration": 0.0, "removed_s": 0.0,
                "head_s": head_s, "tail_s": tail_s}
    removed = []
    for a, b in remove_ranges:
        removed.append((snap_to_frame(a, fps), snap_to_frame(b, fps)))
    for a, b in long_pauses:
        if float(b) - float(a) >= LONG_PAUSE_COMPRESS_S:
            removed.append((snap_to_frame(float(a) + LONG_PAUSE_KEEP_S, fps),
                            snap_to_frame(b, fps)))
    removed.sort()
    kept = []
    cur = start
    new_t = 0.0
    for a, b in removed:
        a2, b2 = max(a, start), min(b, end)
        if b2 <= cur:
            continue
        if a2 > cur:
            kept.append((round(cur, 4), round(a2, 4), round(new_t, 4)))
            new_t += a2 - cur
        cur = max(cur, b2)
    if cur < end:
        kept.append((round(cur, 4), round(end, 4), round(new_t, 4)))
        new_t += end - cur
    return {"kept": kept, "new_duration": round(new_t, 4),
            "removed_s": round((end - start) - new_t, 4),
            "head_s": head_s, "tail_s": tail_s}


def cuts_json(plan):
    """The pre-trim plan as an EDL (``cuts.json``): the same EDL cuts
    the host's video too, so audio and picture stay frame-identical."""
    return {"format": "cuts.json", "version": 1,
            "cuts": [{"source_start": s, "source_end": e, "new_start": n}
                     for s, e, n in plan["kept"]],
            "new_duration": plan["new_duration"]}


def scratch_voice_plan(sentences, wpm=150.0, gap_s=0.3):
    """Scratch-voice-first timing: build the picture before the voice
    exists, then re-time automatically on the real voice.

    ``sentences`` is a list of script lines; each gets
    ``words / (wpm/60)`` seconds, with ``gap_s`` (0.3 s, the
    voice-as-clock gap) between sentences. Returns ``{sentences,
    total_s, wpm, gap_s, note}``.
    """
    wps = float(wpm) / 60.0
    out = []
    t = 0.0
    for text in sentences:
        words = len(str(text).split())
        dur = words / wps if words else 0.0
        out.append({"text": str(text), "words": words,
                    "start_s": round(t, 4), "end_s": round(t + dur, 4),
                    "duration_s": round(dur, 4)})
        t += dur + gap_s
    total = out[-1]["end_s"] if out else 0.0
    return {"sentences": out, "total_s": round(total, 4),
            "wpm": float(wpm), "gap_s": float(gap_s),
            "note": "Scratch timing voice (never shipped): build the "
                    "picture to these times; re-time automatically when "
                    "the real voice lands."}


def loudnorm_measure_command(input_path, target_lufs=MASTER_LUFS,
                             tp=MASTER_TP_DB, lra=MASTER_LRA):
    """First pass of two-pass loudnorm: measure, print JSON, discard."""
    return ["ffmpeg", "-i", str(input_path), "-vn", "-af",
            f"loudnorm=I={target_lufs}:TP={tp}:LRA={lra}:print_format=json",
            "-f", "null", "-"]


def loudnorm_apply_command(input_path, output_path, measured,
                           target_lufs=MASTER_LUFS, tp=MASTER_TP_DB,
                           lra=MASTER_LRA):
    """Second pass of two-pass loudnorm: linear, with the measured values.

    ``measured`` is the JSON from the measure pass:
    ``{input_i, input_tp, input_lra, input_thresh, target_offset}``.
    One pass is dynamic mode and crushes SFX transients; loudnorm
    upsamples internally to 192 kHz, so ``-ar 48000`` is set to keep
    96 kHz out of the AAC. Default target -14 LUFS (the master);
    pass ``target_lufs=TALKCRAFT_MASTER_LUFS`` (-15) for the narration-
    film variant.
    """
    required = ("input_i", "input_tp", "input_lra", "input_thresh",
                "target_offset")
    missing = [k for k in required if k not in measured]
    if missing:
        raise ValueError(f"loudnorm_apply_command: measured values missing: "
                         f"{missing}")
    filt = (f"loudnorm=I={target_lufs}:TP={tp}:LRA={lra}:"
            f"measured_I={measured['input_i']}:"
            f"measured_TP={measured['input_tp']}:"
            f"measured_LRA={measured['input_lra']}:"
            f"measured_thresh={measured['input_thresh']}:"
            f"offset={measured['target_offset']}:linear=true")
    return ["ffmpeg", "-y", "-i", str(input_path), "-af", filt,
            "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
            str(output_path)]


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
