"""Living Pen — film_typography: lyric / caption typography rules.

Lyric videos live or die by their type, so the numbers are pinned
down here instead of guessed per video. The rules come from the
studied caption/karaoke skills (motion-skills caption-animation +
kinetic-typography, video-editor-skills captions, video-talkcraft
subtitles, lemomo-opuscar readcheck, open-video-edit captions):

- one line, max 42 characters (a sentence's last word may stretch
  the line to ~50 rather than sit alone);
- min 0.9 s on screen, end +0.25 s after the last word;
- type >= 3% of frame height; subtitles >= 56 px (>= 5.2% of 1080p
  height, 60 px recommended); karaoke words 56-80 px, stroke 2-6 px;
- 9:16 safe box 900x1400 (top ~120 px, bottom ~320 px, right ~120 px
  clear); 9:16 caption band 55-70% of frame height;
- keyword-pop highlight at most 3 times per film;
- plain subtitles: no punctuation at all (half-width dots between
  digits/model numbers excepted);
- word-level karaoke: word timings from the transcript, never an
  even split; per-word pop spring (damping 12, mass 0.6, stiffness
  200), scale 0.6 -> 1 with overshoot, active word #FFE45E;
- caption cleaning: clean, not verbatim (stutters, cut-off words,
  drawn-out fillers and self-corrections removed; grammar fixed,
  voice kept).

All functions are pure Python (no rendering). Arabic text is never
split into letters: paging and wrapping work on whole words.
"""

from __future__ import annotations

import math
import re

__all__ = [
    "wrap_caption",
    "clean_caption",
    "plain_subtitle",
    "page_words",
    "detect_even_split",
    "check_karaoke_timing",
    "pop_scale",
    "karaoke_frame",
    "min_type_px",
    "subtitle_min_px",
    "caption_safe_box",
    "caption_band_9_16",
    "read_time_s",
    "validate_caption",
    "check_film_captions",
    "MAX_CHARS_PER_LINE",
    "MAX_CHARS_LAST_WORD_STRETCH",
    "MIN_ON_SCREEN_S",
    "TAIL_S",
    "MIN_TYPE_FRACTION",
    "SUBTITLE_MIN_PX",
    "SUBTITLE_MIN_FRACTION",
    "KARAOKE_MIN_PX",
    "KARAOKE_MAX_PX",
    "KARAOKE_STROKE_MIN_PX",
    "KARAOKE_STROKE_MAX_PX",
    "KARAOKE_HIGHLIGHT",
    "KEYWORD_POP_MAX_PER_FILM",
    "SAFE_BOX_W",
    "SAFE_BOX_H",
    "CAPTION_BAND_9_16_TOP",
    "CAPTION_BAND_9_16_BOTTOM",
    "POP_DAMPING",
    "POP_MASS",
    "POP_STIFFNESS",
    "POP_START_SCALE",
    "KARAOKE_MAX_WORDS_PER_PAGE",
    "KARAOKE_PAGE_GAP_S",
]

MAX_CHARS_PER_LINE = 42
MAX_CHARS_LAST_WORD_STRETCH = 50  # last word may stretch a line to ~50
MIN_ON_SCREEN_S = 0.9      # shortest time a caption stays on screen
TAIL_S = 0.25              # caption ends 0.25 s after the last word
MIN_TYPE_FRACTION = 0.03   # type >= 3% of frame height
SUBTITLE_MIN_PX = 56       # subtitles >= 56 px at 1080p height
SUBTITLE_MIN_FRACTION = 0.052  # ... >= 5.2% of 1080p frame height
KARAOKE_MIN_PX = 56        # karaoke words 56-80 px (at 1080x1920)
KARAOKE_MAX_PX = 80
KARAOKE_STROKE_MIN_PX = 2  # 2-6 px solid outline
KARAOKE_STROKE_MAX_PX = 6
KARAOKE_HIGHLIGHT = "#FFE45E"  # active-word accent colour
KEYWORD_POP_MAX_PER_FILM = 3   # keyword-pop highlight, max 3 per film
SAFE_BOX_W = 900.0         # 9:16 universal safe centre (1080x1920 ref)
SAFE_BOX_H = 1400.0
CAPTION_BAND_9_16_TOP = 0.55    # 9:16 captions live at 55-70% height
CAPTION_BAND_9_16_BOTTOM = 0.70
# Per-word pop spring (caption-animation): damping 12, mass 0.6,
# stiffness 200, scale 0.6 -> 1 with overshoot.
POP_DAMPING = 12.0
POP_MASS = 0.6
POP_STIFFNESS = 200.0
POP_START_SCALE = 0.6
KARAOKE_MAX_WORDS_PER_PAGE = 4  # 1-4 word pages
KARAOKE_PAGE_GAP_S = 0.5        # new page at a gap >= 0.5 s


# ------------------------------------------------------------------ wrap
def wrap_caption(text, max_chars=MAX_CHARS_PER_LINE):
    """Wrap caption text into lines of at most ``max_chars`` characters.

    Words are never split. A sentence's last word may stretch its
    line to ~50 characters rather than sit alone on a line of its own.
    Returns a list of lines.
    """
    words = str(text).split()
    if not words:
        return []
    lines = []
    cur = words[0]
    for word in words[1:]:
        if len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    # Last-word rule: a lone final word joins the previous line when
    # the stretched line stays within ~50 characters.
    if (len(lines) >= 2 and len(lines[-1].split()) == 1
            and len(lines[-2]) + 1 + len(lines[-1])
            <= MAX_CHARS_LAST_WORD_STRETCH):
        lines[-2] = lines[-2] + " " + lines[-1]
        lines.pop()
    return lines


# -------------------------------------------------------------- cleaning
# A token with one character repeated 3+ times is a drawn-out filler
# ("uuum", "hããã", "ééé") — dropped. Plain "um" is NOT dropped: in
# Portuguese it is the article "a".
_REPEAT_RE = re.compile(r"(.)\1{2,}")
_FILLER_TOKENS = {"uh", "er", "hmm", "umm", "uhh", "erm", "huh"}
_STUTTER_RE = re.compile(r"\b([A-Za-z\u0600-\u06FF]+)-"
                         r"([A-Za-z\u0600-\u06FF]+)\b")
_CORRECTION_RE = re.compile(r"\b(a|an|the), (a|an|the)\b",
                            flags=re.IGNORECASE)


def clean_caption(text):
    """Clean a caption: clean, not verbatim.

    - stutters ``"pro-product"`` -> ``"product"``, ``"da-da"`` -> ``"da"``
    - cut-off words ``"es--"``, ``"A--"`` -> gone
    - drawn-out fillers ``"uuum"``, ``"hããã"`` -> gone
    - self-corrections ``"get a, an appointment"`` -> ``"get an appointment"``
    - double punctuation ``",,"`` -> ``","``
    Grammar is fixed, voice is kept; expressions and swear words stay.
    """
    out = []
    for token in str(text).split():
        # Cut-off word: ends in -- / —.
        if token.endswith(("--", "—")) or re.search(r"--$", token):
            continue
        # Split off trailing punctuation so "da-da," still stutters.
        m = re.match(r"^(\S+?)([,.!?;:]+)$", token)
        core, punct = (m.group(1), m.group(2)) if m else (token, "")
        if core in _FILLER_TOKENS or _REPEAT_RE.search(core):
            continue
        # Stutter: "pro-product" -> "product" (second part starts with
        # the first, or is identical to it).
        m = _STUTTER_RE.fullmatch(core)
        if m and (m.group(2).startswith(m.group(1))
                  or m.group(2) == m.group(1)):
            core = m.group(2)
        out.append(core + punct)
    text = " ".join(out)
    # Self-correction: "a, an X" -> "an X" (keep the second article).
    text = _CORRECTION_RE.sub(lambda m: m.group(2), text)
    text = text.replace(",,", ",")
    return re.sub(r"\s+", " ", text).strip()


def plain_subtitle(text):
    """Plain subtitles: no punctuation at all.

    Half-width dots between digits/model numbers are excepted
    (``"3.5"``, ``"v2.0"`` keep their dot). Hyphens/dashes become
    spaces so words never glue together.
    """
    text = str(text)
    text = re.sub(r"(?<!\d)\.(?!\d)", "", text)  # dots not between digits
    text = re.sub(r"[,!?;:'\"()\[\]{}]", "", text)
    text = re.sub(r"[-–—]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# --------------------------------------------------------------- karaoke
def page_words(word_times, max_words=KARAOKE_MAX_WORDS_PER_PAGE,
               max_gap_s=KARAOKE_PAGE_GAP_S):
    """Page word timings into 1-4 word pages.

    ``word_times`` is ``[(word, start_s, end_s), ...]`` in time order.
    A new page starts after ``max_words`` words or a gap >=
    ``max_gap_s`` between words. Returns a list of pages (each a list
    of ``(word, start, end)`` tuples).
    """
    pages = []
    cur = []
    prev_end = None
    for item in word_times:
        word, start, end = item[0], float(item[1]), float(item[2])
        if cur and (len(cur) >= max_words
                    or (prev_end is not None
                        and start - prev_end >= max_gap_s)):
            pages.append(cur)
            cur = []
        cur.append((word, start, end))
        prev_end = end
    if cur:
        pages.append(cur)
    return pages


def detect_even_split(word_times, tolerance_s=0.001):
    """Even-split fakery detector: True when every word has the same
    duration (to ``tolerance_s``) while the words differ in length.

    Word-level timing must come from the transcript; an even split
    drifts visibly. Returns False for a single word or empty input.
    """
    if len(word_times) < 2:
        return False
    durations = [float(w[2]) - float(w[1]) for w in word_times]
    words = [str(w[0]) for w in word_times]
    if len(set(words)) < 2:
        return False
    first = durations[0]
    return all(abs(d - first) <= tolerance_s for d in durations)


def check_karaoke_timing(word_times):
    """Validate word-level karaoke timings; returns violation strings.

    Flags even-split fakery, overlapping words, and zero-length words.
    """
    violations = []
    if detect_even_split(word_times):
        violations.append(
            "even-split karaoke: all words share one duration — "
            "re-transcribe for real word timings, never fake them")
    prev_end = None
    for word, start, end in word_times:
        start, end = float(start), float(end)
        if end <= start:
            violations.append(f"word {word!r} has zero/negative duration")
        if prev_end is not None and start < prev_end:
            violations.append(
                f"word {word!r} starts at {start}s before the previous "
                f"word ends at {prev_end}s")
        prev_end = end if prev_end is None else max(prev_end, end)
    return violations


def pop_scale(elapsed_s, duration_s=0.35):
    """Per-word pop spring: scale 0.6 -> 1 with overshoot.

    Closed-form underdamped spring (stiffness 200, damping 12,
    mass 0.6): 0.6 at t=0, overshoots past 1.0, settles at 1.0.
    ``duration_s`` is the pop length; after it the scale is 1.0.
    """
    t = float(elapsed_s)
    if t <= 0:
        return POP_START_SCALE
    if t >= duration_s:
        return 1.0
    w0 = math.sqrt(POP_STIFFNESS / POP_MASS)
    zeta = POP_DAMPING / (2.0 * math.sqrt(POP_STIFFNESS * POP_MASS))
    wd = w0 * math.sqrt(1.0 - zeta * zeta)
    decay = math.exp(-zeta * w0 * t)
    s = 1.0 - decay * (math.cos(wd * t)
                       + (zeta / math.sqrt(1.0 - zeta * zeta))
                       * math.sin(wd * t))
    return round(POP_START_SCALE + (1.0 - POP_START_SCALE) * s, 4)


def karaoke_frame(word_times, t):
    """The active karaoke word at time ``t``: ``{word, index, scale}``,
    or None when no word is active. The active word pops (scale from
    :func:`pop_scale`) and takes the ``#FFE45E`` highlight."""
    for i, (word, start, end) in enumerate(word_times):
        if float(start) <= float(t) < float(end):
            return {"word": word, "index": i,
                    "scale": pop_scale(float(t) - float(start)),
                    "highlight": KARAOKE_HIGHLIGHT}
    return None


# ------------------------------------------------------------------ sizes
def min_type_px(frame_height):
    """Minimum readable type: >= 3% of frame height (in px)."""
    return MIN_TYPE_FRACTION * float(frame_height)


def subtitle_min_px(frame_height):
    """Subtitle minimum: >= 56 px, i.e. >= 5.2% of 1080p height,
    scaled to the frame height."""
    return max(SUBTITLE_MIN_PX,
               SUBTITLE_MIN_FRACTION * float(frame_height))


def caption_safe_box(width, height):
    """The 9:16 universal safe box (900x1400 at 1080x1920), scaled.

    Returns ``(x, y, w, h)`` in frame pixels, centred. At 1080x1920
    this is x=90, y=260, w=900, h=1400.

    Single source of truth for the safe box: :mod:`film_check`
    re-exports this function (and ``SAFE_BOX_W``/``SAFE_BOX_H``)
    instead of defining its own copy (audit 2026-12-07).
    """
    sx = float(width) / 1080.0
    sy = float(height) / 1920.0
    w = SAFE_BOX_W * sx
    h = SAFE_BOX_H * sy
    return ((float(width) - w) / 2.0, (float(height) - h) / 2.0, w, h)


def caption_band_9_16(frame_height):
    """9:16 caption band: 55-70% of frame height. Returns ``(y_top,
    y_bottom)`` in frame pixels."""
    return (CAPTION_BAND_9_16_TOP * float(frame_height),
            CAPTION_BAND_9_16_BOTTOM * float(frame_height))


def read_time_s(word_count):
    """Read time: ``max(1.5, words x 0.35 + 0.5)`` seconds."""
    return max(1.5, float(word_count) * 0.35 + 0.5)


# -------------------------------------------------------------- validation
def validate_caption(caption, frame_width=1080, frame_height=1920):
    """Validate one caption ``{text, start_s, end_s, ...}``.

    Optional keys: ``font_size_px``, ``last_word_end_s`` (the last
    word's end — the caption must end >= 0.25 s after it), ``x``/``y``/
    ``w``/``h`` (box — must sit inside the 9:16 safe box),
    ``keyword_pop`` (bool). Returns a list of violation strings.
    """
    violations = []
    text = str(caption.get("text", ""))
    for line in text.split("\n"):
        if len(line) > MAX_CHARS_PER_LINE:
            violations.append(
                f"line of {len(line)} chars exceeds the "
                f"{MAX_CHARS_PER_LINE}-char maximum: {line[:30]!r}...")
    start = float(caption.get("start_s", 0.0))
    end = float(caption.get("end_s", 0.0))
    if end - start < MIN_ON_SCREEN_S:
        violations.append(
            f"caption on screen {end - start:.2f}s, under the "
            f"{MIN_ON_SCREEN_S}s minimum")
    last_word_end = caption.get("last_word_end_s")
    if last_word_end is not None and end < float(last_word_end) + TAIL_S:
        violations.append(
            f"caption ends {end:.2f}s, under last-word end "
            f"{float(last_word_end):.2f}s + {TAIL_S}s tail")
    font_size = caption.get("font_size_px")
    if font_size is not None and float(font_size) < min_type_px(frame_height):
        violations.append(
            f"type {font_size}px is under 3% of frame height "
            f"({min_type_px(frame_height):.1f}px)")
    if all(k in caption for k in ("x", "y", "w", "h")):
        bx, by, bw, bh = caption_safe_box(frame_width, frame_height)
        x, y, w, h = (float(caption[k]) for k in ("x", "y", "w", "h"))
        if (x < bx or y < by or x + w > bx + bw or y + h > by + bh):
            violations.append(
                "caption box leaves the 9:16 safe box "
                f"({bx:.0f},{by:.0f} {bw:.0f}x{bh:.0f})")
    return violations


def check_film_captions(captions, frame_width=1080, frame_height=1920):
    """Validate a film's captions; returns ``{violations, keyword_pops}``.

    Per-caption violations from :func:`validate_caption`, plus the
    film-level rule: keyword-pop highlight at most 3 times per film.
    """
    violations = []
    pops = 0
    for caption in captions:
        violations.extend(validate_caption(caption, frame_width,
                                           frame_height))
        if caption.get("keyword_pop"):
            pops += 1
    if pops > KEYWORD_POP_MAX_PER_FILM:
        violations.append(
            f"keyword-pop used {pops} times, over the "
            f"{KEYWORD_POP_MAX_PER_FILM}-per-film maximum")
    return {"violations": violations, "keyword_pops": pops}


def kinetic_phrase_check(phrases, enter_s=0.25, exit_s=0.15):
    """Check kinetic-type phrases (words themselves are the picture).

    Each phrase is a dict with text/start_s/end_s and optional
    hero_words (list of indices). Rules, from scratch: 1-4 words and
    at most 3 lines on screen at once; exactly one hero word; the
    readable hold (duration minus entrance and exit) is at least
    max(0.35s, 0.3s per word); a single-word label stays >= 0.8s in
    total; phrases do not overlap. Returns a list of violations.
    """
    violations = []
    prev_end = None
    for i, ph in enumerate(phrases):
        text = str(ph.get("text", ""))
        words = text.split()
        start = float(ph.get("start_s", 0.0))
        end = float(ph.get("end_s", 0.0))
        dur = end - start
        if not 1 <= len(words) <= 4:
            violations.append(
                f"phrase {i}: {len(words)} words, outside 1-4")
        if text.count("\n") + 1 > 3:
            violations.append(f"phrase {i}: over 3 lines")
        heroes = ph.get("hero_words", [0] if words else [])
        if len(heroes) != 1:
            violations.append(
                f"phrase {i}: {len(heroes)} hero words, need exactly 1")
        elif words and not 0 <= int(heroes[0]) < len(words):
            violations.append(f"phrase {i}: hero index out of range")
        hold = dur - float(enter_s) - float(exit_s)
        need = max(0.35, 0.3 * len(words))
        if hold < need:
            violations.append(
                f"phrase {i}: readable hold {hold:.2f}s under {need:.2f}s "
                f"for {len(words)} word(s) - cut words, do not speed up")
        if len(words) == 1 and dur < 0.8:
            violations.append(
                f"phrase {i}: single-word label {dur:.2f}s under 0.8s")
        if prev_end is not None and start < prev_end:
            violations.append(f"phrase {i}: overlaps the previous phrase")
        prev_end = max(prev_end or end, end)
    return violations


def caption_qc_plan(captions, max_cps=20.0, max_line_chars=42,
                    min_duration_s=0.8, max_duration_s=7.0,
                    min_gap_s=0.08):
    """QC a caption track: reading speed, line length, timing hygiene.

    Each caption is a dict with text/start_s/end_s. Reports per-caption
    characters-per-second (visible chars, newlines excluded), the
    longest line, and violations: over max_cps, line over
    max_line_chars, duration outside [min,max], overlap with the
    previous caption, or a gap under min_gap_s (flicker). Pure plan;
    nothing is retimed.
    """
    if max_cps <= 0 or max_line_chars <= 0:
        raise ValueError("max_cps and max_line_chars must be positive")
    if not 0 < min_duration_s <= max_duration_s or min_gap_s < 0:
        raise ValueError("bad duration/gap limits")
    rows, violations, prev_end = [], [], None
    for i, cap in enumerate(captions):
        text = str(cap.get("text", ""))
        start, end = float(cap["start_s"]), float(cap["end_s"])
        dur = end - start
        if dur <= 0:
            raise ValueError(f"caption {i}: end_s must exceed start_s")
        chars = len(text.replace("\n", ""))
        cps = chars / dur
        longest = max((len(ln) for ln in text.split("\n")), default=0)
        gap = None if prev_end is None else start - prev_end
        rows.append({"index": i, "duration_s": dur, "chars": chars,
                     "cps": cps, "longest_line": longest, "gap_s": gap})
        if cps > max_cps:
            violations.append(f"caption {i}: {cps:.1f} cps over {max_cps}")
        if longest > max_line_chars:
            violations.append(
                f"caption {i}: line {longest} chars over {max_line_chars}")
        if dur < min_duration_s:
            violations.append(f"caption {i}: {dur:.2f}s under minimum")
        if dur > max_duration_s:
            violations.append(f"caption {i}: {dur:.2f}s over maximum")
        if gap is not None and gap < 0:
            violations.append(f"caption {i}: overlaps previous caption")
        elif gap is not None and gap < min_gap_s:
            violations.append(f"caption {i}: gap {gap:.3f}s flickers")
        prev_end = max(prev_end or end, end)
    return {"rows": rows, "violations": violations,
            "ok": not violations,
            "max_cps_seen": max((r["cps"] for r in rows), default=0.0)}


_FORMAT_FEATURES = {
    "srt": {"timing", "plain_text"},
    "vtt": {"timing", "plain_text", "position", "bold_italic"},
    "ass": {"timing", "plain_text", "position", "bold_italic", "colour",
            "karaoke_sweep", "font", "outline", "animation_tags"},
    "ttml": {"timing", "plain_text", "position", "colour", "font"},
}


def subtitle_format_loss_plan(features, target):
    """Report what a subtitle export target cannot carry.

    ``features`` is an iterable of feature names the track uses;
    ``target`` one of srt/vtt/ass/ttml. Returns kept vs lost (sorted)
    and lossless flag, so an export never silently drops karaoke
    sweeps or styling. Unknown target/feature raises ValueError.
    """
    target = str(target).lower()
    if target not in _FORMAT_FEATURES:
        raise ValueError(f"unknown subtitle format: {target}")
    used = {str(f) for f in features}
    known = set().union(*_FORMAT_FEATURES.values())
    unknown = used - known
    if unknown:
        raise ValueError(f"unknown features: {sorted(unknown)}")
    kept = sorted(used & _FORMAT_FEATURES[target])
    lost = sorted(used - _FORMAT_FEATURES[target])
    return {"target": target, "kept": kept, "lost": lost,
            "lossless": not lost}
