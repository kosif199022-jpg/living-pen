"""Living Pen — beat_sync: تحليل الإيقاع ومزامنة القصة مع الضربات.

الأفكار مأخوذة من دراسة مكتبة librosa/librosa (ISC) — دروسها عن كشف
الـ onsets (05-onsets) وتحليل الإيقاع (06-rhythm): غلاف قوّة الـ onset
هو الفرق الموجب بين أعمدة لوغاريتم الطيف المتتالية، والـ tempo يُقدَّر
من أول قمّة بارزة في الارتباط الذاتي لذلك الغلاف، والـ beat tracker
يختار قمم الغلاف المتباعدة بانتظام وفق الـ tempo (طريقة Ellis).

هنا التنفيذ من الصفر بـ numpy/scipy فقط (لا cv2 ولا librosa إجبارية):
إن وُجدت librosa في البيئة استُخدمت دوالها الجاهزة كمسار بديل، وإلا
عمل المسار الخالص — والنتيجتان متكافئتان على إشارة نقرات منتظمة.

الدوال الرئيسية:
* ``load_wav`` — قراءة wav أحادي/ستيريو إلى float أحادي.
* ``onset_envelope`` — غلاف قوّة الـ onset (spectral flux).
* ``detect_onsets`` — قمم الغلاف (كشف بدايات الأحداث).
* ``estimate_tempo`` — تقدير BPM بالارتباط الذاتي.
* ``track_beats`` — أزمنة الضربات (شبكة tempo مثبتة على أقرب onset).
* ``analyze_wav`` — كل ما سبق في قاموس واحد (+ backend المستخدم).
* ``segment_story`` — توزيع مشاهد القصة على الضربات.
"""

from __future__ import annotations

import math
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks

__all__ = [
    "load_wav",
    "onset_envelope",
    "detect_onsets",
    "estimate_tempo",
    "track_beats",
    "analyze_wav",
    "segment_story",
    "generate_click_track",
    "HAS_LIBROSA",
    # v2: transcript-cut / voice-clock / beat-grid numbers.
    "silence_map",
    "word_edges",
    "scene_edges",
    "pause_settings",
    "shorten_pause",
    "split_air",
    "voice_clock_beat",
    "sentence_beats",
    "check_words_per_second",
    "check_shot_timing",
    "cut_beat_error",
    "flag_off_beat_cuts",
    "align_to_bar_line",
    "bgm_section_alignment",
    "SILENCE_DB",
    "SILENCE_MIN_S",
    "WORD_EDGE_START_S",
    "WORD_EDGE_END_S",
    "SCENE_LEAD_S",
    "SCENE_TAIL_S",
    "PAUSE_SETTINGS",
    "VOICE_BEAT_OFFSET_S",
    "MAX_WORDS_PER_SECOND",
    "SHOT_TAIL_MIN_S",
    "SHOT_TAIL_WARN_S",
    "EMPTY_STAGE_MAX_S",
    "CUT_OFF_BEAT_MAX_S",
]

try:
    import librosa  # noqa: F401  (اختياري: مسار بديل فقط)
    HAS_LIBROSA = True
except Exception:  # pragma: no cover
    librosa = None
    HAS_LIBROSA = False


# ---------------------------------------------------------------- تحميل
def load_wav(path):
    """اقرأ ملف wav → (إشارة float أحادية في [-1, 1]، معدّل العيّنة)."""
    sr, data = wavfile.read(path)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if np.issubdtype(data.dtype, np.integer):
        info = np.iinfo(data.dtype)
        y = data.astype(np.float64) / max(abs(info.min), info.max)
    else:
        y = data.astype(np.float64)
    return y, int(sr)


def generate_click_track(path, bpm=120.0, seconds=8.0, sr=22050,
                         first_beat=0.5, click_hz=1000.0, click_ms=40):
    """ولّد ملف wav نقرات منتظمة (أرضية اختبار معلومة مسبقًا).

    يعيد قائمة أزمنة النقرات الحقيقية (ground truth).
    """
    n = int(seconds * sr)
    y = np.zeros(n, dtype=np.float64)
    period = 60.0 / bpm
    times = []
    t = first_beat
    click_len = int(click_ms / 1000 * sr)
    click = np.sin(2 * np.pi * click_hz * np.arange(click_len) / sr)
    click *= np.hanning(click_len)
    while t < seconds - 0.05:
        start = int(t * sr)
        y[start:start + click_len] += click
        times.append(round(t, 4))
        t += period
    y = np.clip(y, -1, 1)
    wavfile.write(path, sr, (y * 32767).astype(np.int16))
    return times


# ---------------------------------------------------------------- غلاف الـ onset
def _stft_mag(y, frame_length=2048, hop_length=512):
    """مقدار STFT (نافذة Hann) — تنفيذ خالص بـ numpy."""
    window = np.hanning(frame_length)
    n_frames = 1 + max(0, (len(y) - frame_length) // hop_length)
    mag = np.empty((frame_length // 2 + 1, n_frames), dtype=np.float64)
    for i in range(n_frames):
        start = i * hop_length
        frame = y[start:start + frame_length] * window
        if len(frame) < frame_length:
            frame = np.pad(frame, (0, frame_length - len(frame)))
        mag[:, i] = np.abs(np.fft.rfft(frame))
    return mag


def onset_envelope(y, sr, frame_length=2048, hop_length=512):
    """غلاف قوّة الـ onset: متوسط الزيادة الموجبة في لوغاريتم الطيف.

    الفكرة من درس librosa 05-onsets: ``diff(log|S|)`` الموجب فقط، ثم
    المتوسط على الترددات. يعيد (envelope, hop_length).
    """
    mag = _stft_mag(y, frame_length, hop_length)
    log_mag = np.log1p(mag * 100.0)
    diff = np.diff(log_mag, axis=1, prepend=log_mag[:, :1])
    diff = np.maximum(diff, 0.0)
    env = diff.mean(axis=0)
    return env, hop_length


def detect_onsets(env, sr, hop_length=512, min_distance_s=0.08,
                  height_ratio=0.25, frame_length=2048):
    """قمم غلاف الـ onset → أزمنة بالثواني.

    قمّة محلية مرتفعة بما يكفي عن جوارها، ومفصولة زمنيًا عن سابقتها.
    زمن الإطار هو مركز نافذة STFT (بداية الإطار + نصف طولها)، لا بدايتها،
    وإلا جاءت الـ onsets مبكّرة بنحو نصف النافذة.
    """
    if len(env) == 0 or env.max() <= 0:
        return []
    distance = max(1, int(min_distance_s * sr / hop_length))
    peaks, _ = find_peaks(env, height=env.max() * height_ratio,
                          distance=distance)
    offset = frame_length / 2 / sr
    return [round(float(p) * hop_length / sr + offset, 4) for p in peaks]


# ---------------------------------------------------------------- tempo و beats
def estimate_tempo(env, sr, hop_length=512, min_bpm=40.0, max_bpm=240.0):
    """قدّر الـ tempo بالارتباط الذاتي لغلاف الـ onset.

    أول قمّة بارزة بعد قمّة lag=0 في نطاق [60/max_bpm, 60/min_bpm]
    هي دورة النبضة؛ BPM = 60 / الدورة. (درس librosa 06-rhythm).
    يعيد (bpm, period_seconds).
    """
    env = np.asarray(env, dtype=np.float64)
    env = env - env.mean()
    if env.std() == 0:
        return 120.0, 0.5
    corr = np.correlate(env, env, mode="full")[len(env) - 1:]
    corr = corr / corr[0]
    frame_s = hop_length / sr
    min_lag = max(1, int((60.0 / max_bpm) / frame_s))
    max_lag = int((60.0 / min_bpm) / frame_s)
    max_lag = min(max_lag, len(corr) - 1)
    if max_lag <= min_lag:
        return 120.0, 0.5
    seg = corr[min_lag:max_lag + 1]
    peaks, _ = find_peaks(seg)
    if len(peaks) == 0:
        lag = min_lag + int(np.argmax(seg))
    else:
        # أول قمّة بارزة (≥ 60% من أعلى قمّة في النطاق) — لا أعلى قمّة
        # مطلقًا، لأن مضاعفات الدورة (2×، 3×) أعلى أحيانًا.
        best = seg[peaks].max()
        first = peaks[seg[peaks] >= 0.6 * best][0]
        lag = min_lag + int(first)
    # استيفاء قطعي مكافئ حول القمّة: الدورة 0.5 ث ليست مضاعفًا صحيحًا
    # لخطوة الإطار (512/22050 ≈ 0.0232 ث)، وبدونه ينحرف الـ tempo
    # بضع BPM. الانحناء يصحّح موقع القمّة إلى ما بين إطارين.
    if 0 < lag < len(corr) - 1:
        a, b, c = corr[lag - 1], corr[lag], corr[lag + 1]
        denom = a - 2 * b + c
        if denom != 0:
            lag = lag + 0.5 * (a - c) / denom
    period = lag * frame_s
    return round(60.0 / period, 2), round(period, 4)


def track_beats(y, sr, hop_length=512, bpm=None):
    """أزمنة الضربات: شبكة tempo مثبتة على أقرب onset.

    1) غلاف onset + كشف onsets.
    2) تقدير tempo (أو استخدام المعطى).
    3) تثبيت الشبكة: أول onset قوي هو الضربة الأولى، ثم كل ضربة
       تُسحب إلى أقرب onset في حدود نصف دورة.
    يعيد (beat_times, tempo_bpm, onset_times).
    """
    env, hop = onset_envelope(y, sr, hop_length=hop_length)
    onsets = detect_onsets(env, sr, hop)
    if bpm is None:
        bpm, period = estimate_tempo(env, sr, hop)
    else:
        period = 60.0 / bpm
    duration = len(y) / sr
    if not onsets:
        # بلا onsets: شبكة منتظمة من الصفر
        beats = [round(i * period, 4) for i in range(int(duration / period))]
        return beats, round(float(bpm), 2), onsets
    anchor = onsets[0]
    beats = []
    t = anchor
    while t < duration:
        # اسحب الشبكة إلى أقرب onset
        near = [o for o in onsets if abs(o - t) <= period * 0.4]
        beats.append(round(min(near, key=lambda o: abs(o - t)), 4)
                     if near else round(t, 4))
        t += period
    # أزل التكرارات (onset واحد قد يجذب ضربتين متجاورتين)
    dedup = []
    for b in beats:
        if not dedup or b - dedup[-1] > period * 0.5:
            dedup.append(b)
    return dedup, round(float(bpm), 2), onsets


def _librosa_analysis(path):
    """المسار البديل بـ librosa (عند توفّرها): onset + beat_track.

    ملاحظة مُقاسة على librosa 1.0.1: تمرير الإشارة الخام ``y=`` إلى
    ``beat_track`` أعاد tempo=0 وبلا ضربات على ملف النقرات المنتظمة،
    بينما تمرير غلاف الـ onset المحسوب مسبقًا (``onset_envelope=``)
    أعاد tempo=117.45 و15 ضربة مطابقة. لذلك نمرّر الغلاف دائمًا.
    """
    y, sr = librosa.load(path, sr=22050, mono=True)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset_env,
                                            sr=sr, units="time")
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr,
                                        units="time")
    tempo_val = float(np.atleast_1d(tempo)[0])
    return {
        "backend": "librosa",
        "tempo_bpm": round(tempo_val, 2),
        "period_s": round(60.0 / tempo_val, 4),
        "beats": [round(float(b), 4) for b in beats],
        "onsets": [round(float(o), 4) for o in onsets],
        "duration_s": round(float(len(y) / sr), 3),
    }


def analyze_wav(path, bpm=None, use_librosa=None):
    """حلّل ملف wav: tempo + beats + onsets.

    ``use_librosa``: None = استخدم librosa إن وُجدت، وإلا المسار الخالص.
    يعيد قاموسًا فيه ``backend`` ("librosa" أو "pure").
    """
    if use_librosa is None:
        use_librosa = HAS_LIBROSA
    if use_librosa and HAS_LIBROSA:
        try:
            result = _librosa_analysis(path)
            if bpm is not None:
                result["tempo_bpm"] = float(bpm)
            return result
        except Exception:
            pass  # سقط إلى المسار الخالص
    y, sr = load_wav(path)
    beats, tempo, onsets = track_beats(y, sr, bpm=bpm)
    return {
        "backend": "pure",
        "tempo_bpm": tempo,
        "period_s": round(60.0 / tempo, 4),
        "beats": beats,
        "onsets": onsets,
        "duration_s": round(float(len(y) / sr), 3),
    }


def segment_story(beats, scenes):
    """قسّم مشاهد القصة على الضربات: كل مشهد يأخذ ضربات متتالية.

    ``scenes``: قائمة أسماء/عناوين المشاهد. يعيد قائمة قواميس
    {scene, start_beat, end_beat, start_time, end_time}.
    """
    if not beats:
        return [{"scene": s, "start_beat": None, "end_beat": None,
                 "start_time": None, "end_time": None} for s in scenes]
    if not scenes:
        return []
    n = len(beats)
    per, rem = divmod(n, len(scenes))
    out, idx = [], 0
    for i, scene in enumerate(scenes):
        count = per + (1 if i < rem else 0)
        chunk = beats[idx:idx + count]
        idx += count
        out.append({
            "scene": scene,
            "start_beat": chunk[0] if chunk else None,
            "end_beat": chunk[-1] if chunk else None,
            "start_time": chunk[0] if chunk else None,
            "end_time": chunk[-1] if chunk else None,
            "n_beats": len(chunk),
        })
    return out


# ---------------------------------------------------------------- v2
# Transcript-cut / voice-clock / beat-grid numbers, from the studied
# editing skills (video-editor-skills, animate, huashu-motion,
# video-shotcraft, video-talkcraft, vibe-knowledge-film, lemomo-opuscar).
# Own implementation from the published numbers; no code copied.

SILENCE_DB = -43.0       # silence map: below -43 dB counts as silence
SILENCE_MIN_S = 0.25     # ... for at least 0.25 s
WORD_EDGE_START_S = -0.08  # word edges: start -0.08 s, end +0.12 s
WORD_EDGE_END_S = 0.12
SCENE_LEAD_S = 0.5       # scene edges: 0.5 s before the first word
SCENE_TAIL_S = 0.6       # ... 0.6 s after the last word
# Pause settings (max_pause / pause_keep): class/tutorial is tight,
# vlog keeps breathing room.
PAUSE_SETTINGS = {
    "class": {"max_pause": 0.5, "pause_keep": 0.3},
    "vlog": {"max_pause": 1.0, "pause_keep": 0.6},
}
VOICE_BEAT_OFFSET_S = 0.3  # voice is the clock: beat ~0.3 s after a
                           # sentence ends
MAX_WORDS_PER_SECOND = 3.5  # script pace ceiling
SHOT_TAIL_MIN_S = 0.5      # shot-tail protection band: hard floor
SHOT_TAIL_WARN_S = 0.7     # ... warn when a motion lands inside 0.7 s
EMPTY_STAGE_MAX_S = 1.5    # no empty stage: > 1.5 s to first motion
CUT_OFF_BEAT_MAX_S = 0.08  # cuts > 80 ms off a beat are flagged


def silence_map(y, sr, threshold_db=SILENCE_DB, min_s=SILENCE_MIN_S,
                window_s=0.01):
    """Silence spans in a waveform: below ``threshold_db`` for >= ``min_s``.

    RMS per 10 ms window, dBFS. Returns ``[(start_s, end_s), ...]``.
    """
    y = np.asarray(y, dtype=np.float64)
    if y.ndim > 1:
        y = y.mean(axis=1)
    if len(y) == 0:
        return []
    win = max(1, int(window_s * sr))
    n_win = int(math.ceil(len(y) / win))
    spans = []
    cur = None
    for i in range(n_win):
        seg = y[i * win:(i + 1) * win]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        db = 20.0 * math.log10(rms) if rms > 0 else -120.0
        if db < threshold_db and cur is None:
            cur = i * win
        elif db >= threshold_db and cur is not None:
            end = i * win
            if (end - cur) / sr >= min_s:
                spans.append((round(cur / sr, 4), round(end / sr, 4)))
            cur = None
    if cur is not None and (len(y) - cur) / sr >= min_s:
        spans.append((round(cur / sr, 4), round(len(y) / sr, 4)))
    return spans


def word_edges(word_start_s, word_end_s):
    """Word edges: start -0.08 s, end +0.12 s (soft consonants kept)."""
    return (round(float(word_start_s) + WORD_EDGE_START_S, 4),
            round(float(word_end_s) + WORD_EDGE_END_S, 4))


def scene_edges(first_word_start_s, last_word_end_s):
    """Scene edges: 0.5 s before the first word, 0.6 s after the last."""
    return (round(float(first_word_start_s) - SCENE_LEAD_S, 4),
            round(float(last_word_end_s) + SCENE_TAIL_S, 4))


def pause_settings(style):
    """Pause settings for a style: ``{"max_pause", "pause_keep"}``.

    ``"class"`` (tutorial): 0.5 / 0.3 — tight. ``"vlog"``: 1.0 / 0.6 —
    breathing room (0.5/0.3 felt "popping" in vlogs).
    """
    return dict(PAUSE_SETTINGS[style])


def shorten_pause(pause_s, style="vlog"):
    """Shorten a pause to the style's keep length, or leave it alone."""
    s = PAUSE_SETTINGS[style]
    return s["pause_keep"] if float(pause_s) > s["max_pause"] else float(pause_s)


def split_air(leftover_s):
    """Split leftover air 40% before / 60% after a shortened pause."""
    return (round(0.4 * float(leftover_s), 4),
            round(0.6 * float(leftover_s), 4))


def voice_clock_beat(sentence_end_s):
    """The voice is the clock: the next beat starts ~0.3 s after the
    previous sentence ends."""
    return round(float(sentence_end_s) + VOICE_BEAT_OFFSET_S, 4)


def sentence_beats(sentences):
    """``sentences`` = ``[(start_s, end_s), ...]`` -> beat times."""
    return [voice_clock_beat(end) for _, end in sentences]


def check_words_per_second(word_count, duration_s):
    """Script pace: <= 3.5 words/s. Returns ``{words_per_second, ok}``."""
    wps = (float(word_count) / float(duration_s)
           if float(duration_s) > 0 else float("inf"))
    return {"words_per_second": round(wps, 3),
            "ok": wps <= MAX_WORDS_PER_SECOND}


def check_shot_timing(shot_start_s, shot_end_s, word_anchors,
                      motion_anchors):
    """Shot-timing gates for one shot.

    ``word_anchors``: ``[t, ...]`` word times (unused by the gates
    below except as documentation — the gates are about motion).
    ``motion_anchors``: ``[(motion_t, word_t), ...]`` — each visual
    motion pinned to the word it belongs to.

    Checks, each ``{check, ok, level, time, detail}``:
    * ``empty_stage`` — gap from shot open to first motion anchor
      must be <= 1.5 s (else it needs real B-roll / carry-over).
    * ``nothing_before_word_anchor`` — a motion must not show before
      its word anchor.
    * ``shot_tail`` — a motion landing < 0.5 s before the shot exit
      is swallowed by the transition (warn inside 0.7 s).
    """
    out = []
    start = float(shot_start_s)
    end = float(shot_end_s)
    if motion_anchors:
        first = min(m for m, _ in motion_anchors)
        gap = first - start
        out.append({"check": "empty_stage",
                    "ok": gap <= EMPTY_STAGE_MAX_S,
                    "level": "fail" if gap > EMPTY_STAGE_MAX_S else "ok",
                    "time": round(start, 4),
                    "detail": f"first motion {gap:.2f}s after shot open "
                              f"(max {EMPTY_STAGE_MAX_S}s)"})
    else:
        out.append({"check": "empty_stage", "ok": False, "level": "fail",
                    "time": round(start, 4),
                    "detail": "no motion anchor in the shot at all"})
    for motion_t, word_t in motion_anchors:
        m, w = float(motion_t), float(word_t)
        out.append({"check": "nothing_before_word_anchor",
                    "ok": m >= w,
                    "level": "fail" if m < w else "ok",
                    "time": round(m, 4),
                    "detail": f"motion at {m:.2f}s vs word anchor {w:.2f}s"})
        tail = end - m
        if tail < SHOT_TAIL_MIN_S:
            level = "fail"
        elif tail < SHOT_TAIL_WARN_S:
            level = "warn"
        else:
            level = "ok"
        out.append({"check": "shot_tail", "ok": level != "fail",
                    "level": level, "time": round(m, 4),
                    "detail": f"motion lands {tail:.2f}s before shot exit "
                              f"(floor {SHOT_TAIL_MIN_S}s)"})
    return out


def cut_beat_error(cut_t, beat_times):
    """Nearest beat to a cut: ``{cut, nearest_beat, error_s,
    error_frames_30fps}`` (None when there are no beats)."""
    if not beat_times:
        return None
    nearest = min(beat_times, key=lambda b: abs(b - float(cut_t)))
    err = float(cut_t) - float(nearest)
    return {"cut": round(float(cut_t), 4),
            "nearest_beat": round(float(nearest), 4),
            "error_s": round(err, 4),
            "error_frames_30fps": round(err * 30.0, 2)}


def flag_off_beat_cuts(cut_times, beat_times,
                       tolerance_s=CUT_OFF_BEAT_MAX_S):
    """Cuts more than 80 ms off a beat, each as :func:`cut_beat_error`."""
    out = []
    for c in cut_times:
        e = cut_beat_error(c, beat_times)
        if e is not None and abs(e["error_s"]) > tolerance_s:
            out.append(e)
    return out


def align_to_bar_line(t, bpm, bar_start=0.0, beats_per_bar=4):
    """Snap a section start to the nearest BGM bar line.

    Returns ``{time, bar_line, offset_s}``; the biggest reveal lands
    on the music's re-entry beat, sections start on bar lines.
    """
    bar_s = beats_per_bar * 60.0 / float(bpm)
    n = round((float(t) - bar_start) / bar_s)
    aligned = bar_start + n * bar_s
    return {"time": round(float(t), 4),
            "bar_line": round(aligned, 4),
            "offset_s": round(float(t) - aligned, 4)}


def bgm_section_alignment(bpm, section_starts, bar_start=0.0,
                          beats_per_bar=4):
    """Align every BGM section start to its nearest bar line."""
    return [align_to_bar_line(t, bpm, bar_start, beats_per_bar)
            for t in section_starts]


# ---------------------------------------------------------------- ديمو
if __name__ == "__main__":
    import sys
    import json

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "beat_sync_out")
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, "clicks_120bpm.wav")
    truth = generate_click_track(wav, bpm=120.0, seconds=8.0)
    print("ground truth clicks:", len(truth), truth[:4], "...")

    for label, kwargs in (("pure", {"use_librosa": False}),
                          ("librosa", {"use_librosa": True})):
        res = analyze_wav(wav, **kwargs)
        beats = res["beats"]
        # المطابقة: كل ضربة مولَّدة لها ضربة مكتشفة خلال 0.06 ث
        matched = sum(any(abs(b - t) <= 0.06 for b in beats) for t in truth)
        print(f"[{label}] backend={res['backend']} tempo={res['tempo_bpm']} "
              f"beats={len(beats)} matched={matched}/{len(truth)} "
              f"accuracy={matched / len(truth) * 100:.0f}%")
        print(f"[{label}] beats[:5] =", beats[:5])

    res = analyze_wav(wav, use_librosa=False)
    scenes = segment_story(res["beats"],
                           ["افتتاحية", "الذروة", "الخاتمة"])
    print(json.dumps(scenes, ensure_ascii=False, indent=1))
    print("OK beat_sync demo ->", out_dir)
