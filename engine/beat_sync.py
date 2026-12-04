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
