# -*- coding: utf-8 -*-
"""Living Pen — Director mode (وضع المخرج).

The Pen as art director: it writes image-generation prompts from its own
taught lesson rules, and critiques results against those same rules so the
prompt can be revised. Loop: direct -> generate -> critique -> refine.

Honest scope (read before use):
- The Pen directs and critiques from TEXT rules it was taught. It does not
  paint realistic likeness itself, and it cannot see images: ``critique``
  takes structured observations (short text notes supplied by the calling
  agent, who can see the image) plus the direction it issued, and checks
  them against the rules.
- The image-generation step itself is done by an external image model; this
  module only produces the prompt and the critique.
- Deterministic: same input -> same output. Stdlib only, no network.

Rule sources actually read (rule ids are traceable to these files):
- COLLIER-* : teach/archive/collier-art-portrait-painting.md
  (John Collier, The Art of Portrait Painting, 1910 — full read).
- CIVARDI-* : teach/drawing/civardi-drawing-portraits.md
  (Civardi, Drawing Portraits).
- BARGUE-*  : teach/drawing/bargue-drawing-course.md
  (Bargue drawing course).
- GURNEY-*  : teach/drawing/color-and-light-gurney.md
  (Gurney, Color and Light).
- WHITE / PROMPT-* : teach/prompt-writing/prompt-patterns-white.md
  (White et al., Prompt Patterns for Effective LLM Use — full read,
  Scribd doc 753537702; 6 pattern rules + 6 checks, applied 2026-12-05).
- DIRECTOR-RULE-PROMPT-ANATOMY : teach/prompt-writing/
  google-prompt-engineering-guide.md (Google, Prompt Engineering, Feb
  2025 — full read, Scribd doc 846554774; prompt anatomy: role/context
  first, then action, composition, format + aspect ratio, positive
  instructions with at most one negative constraint; applied 2026-12-05).
- AHLFORS-* : teach/math-physics/ahlfors-complex-analysis.md
  (Ahlfors, Complex Analysis, 2nd ed. — stereographic projection,
  conformal maps and Mobius transformations).
- APOSTOL-* : teach/math-physics/apostol-mathematical-analysis.md
  (Apostol, Mathematical Analysis, 2nd ed. — Taylor, Fourier series).
- STEWART-* : teach/math-physics/stewart-calculus-early-transcendentals.md
  (Stewart, Calculus: Early Transcendentals, 8th ed. — vector motion
  and curvature, logistic growth, conics, spring oscillations).
- SPIVAK-*  : teach/math/calculus-on-manifolds-spivak.md
  (Spivak, Calculus on Manifolds — derivative as a linear map,
  change of variables and the Jacobian).
- JUDSON-*  : teach/math-physics/judson-abstract-algebra.md
  (Judson, Abstract Algebra — dihedral symmetry).
- BURTON-*  : teach/math-physics/burton-elementary-number-theory.md
  (Burton, Elementary Number Theory, 7th ed. — Fibonacci and the
  golden ratio).
- AXLER-*   : teach/math-physics/axler-linear-algebra-done-right.md
  (Axler, Linear Algebra Done Right, 2nd ed. — polar decomposition
  and SVD).
- ARTIN-*   : teach/math-physics/artin-algebra-galois-theory.md
  (Artin, Algebra with Galois Theory — roots of unity).

Math/physics rules shape the picture's physics: projection geometry,
local angles, frequency falloff of detail, motion curves and easing,
and compositional symmetry. The engine already has the matching
numeric helpers: living_pen/science/optics.py (Fresnel, refraction,
inverse-square light, fog), colour.py (thirds, dual schemes),
perspective.py (vanishing points, horizon).

NOTE: ``engine/director.py`` already exists and is a different thing (a
Red Rose 2.5D cinema renderer, imported by ``storyboard.py``), so this
module lives in ``pen_director.py`` and does not touch it.
"""

import re

__all__ = ["direct", "critique", "check_prompt_anatomy", "RULES", "KINDS"]

KINDS = ("portrait", "landscape", "figure", "still_life")

# ---------------------------------------------------------------------------
# Rule registry.
# id -> (source file, rule title, kinds it applies to)
# The "title" strings below are the lesson's own rule titles (Arabic).
# ---------------------------------------------------------------------------
RULES = {
    # --- Collier, portrait painting ---
    "COLLIER-1": ("collier-art-portrait-painting.md",
                  "الشبه أولا", ("portrait",)),
    "COLLIER-2": ("collier-art-portrait-painting.md",
                  "الشخصية قبل الزخرفة", ("portrait",)),
    "COLLIER-3": ("collier-art-portrait-painting.md",
                  "ارسم الجالس كما يبدو في العادة", ("portrait",)),
    "COLLIER-5": ("collier-art-portrait-painting.md",
                  "لا كاريكاتير", ("portrait", "figure")),
    "COLLIER-7": ("collier-art-portrait-painting.md",
                  "الكرامة والضبط أولا", ("portrait", "figure")),
    "COLLIER-9": ("collier-art-portrait-painting.md",
                  "الرسم الدقيق أساس الحرية", ("portrait", "figure")),
    # --- Civardi, drawing portraits ---
    "CIVARDI-6": ("civardi-drawing-portraits.md",
                  "الشبه جسدي ونفسي معا، والطريق من العام إلى الخاص",
                  ("portrait",)),
    "CIVARDI-7": ("civardi-drawing-portraits.md",
                  "التأطير: اختر ما ترسمه من الإنسان قبل أن ترسمه",
                  ("portrait",)),
    "CIVARDI-8": ("civardi-drawing-portraits.md",
                  "الحجم: الوجه ثلثا الحقيقي حدا أقصى، وموضعه فوق المركز قليلا",
                  ("portrait",)),
    "CIVARDI-9": ("civardi-drawing-portraits.md",
                  "اختيار الوضعية: طبيعية مريحة، وعلى بعد مترين، وثلاثة أرباع الأنجع",
                  ("portrait", "figure")),
    "CIVARDI-10": ("civardi-drawing-portraits.md",
                   "الثياب: تخبر عن الشخصية والعصر", ("portrait", "figure")),
    "CIVARDI-11": ("civardi-drawing-portraits.md",
                   "الخلفية: سادة غير متطفلة، ولا تطغى على الوجه أبدا",
                   ("portrait",)),
    "CIVARDI-12": ("civardi-drawing-portraits.md",
                   "الإضاءة العملية: مصدر واحد منتشر بلطف، أعلى قليلا ومن الجانب",
                   ("portrait", "figure", "still_life")),
    "CIVARDI-22": ("civardi-drawing-portraits.md",
                   "النسب: الوجه ثلاثة أثلاث متساوية", ("portrait",)),
    # --- Bargue, drawing course ---
    "BARGUE-7": ("bargue-drawing-course.md",
                 "النقاط القصوى أولا: مستطيل الإحاطة",
                 ("figure", "still_life", "landscape")),
    "BARGUE-14": ("bargue-drawing-course.md",
                  "حد الظل قبل أي نمذجة", ("figure", "still_life", "landscape")),
    "BARGUE-16": ("bargue-drawing-course.md",
                  "لا تحدد أنصاف الدرجات", ("figure", "still_life", "landscape")),
    "BARGUE-17": ("bargue-drawing-course.md",
                  "القيمة: المحلية والضوئية",
                  ("figure", "still_life", "landscape")),
    # --- Gurney, color and light ---
    "GURNEY-3": ("color-and-light-gurney.md",
                 "اختر خطة إضاءة واحدة والتزم بها",
                 ("landscape", "still_life")),
    "GURNEY-4": ("color-and-light-gurney.md",
                 "ضوء النهار ثلاثة أنظمة تعمل معا", ("landscape",)),
    "GURNEY-7": ("color-and-light-gurney.md",
                 "افصل النور عن الظل بفاصل خمس درجات قيمية",
                 ("portrait", "landscape", "figure", "still_life")),
    "GURNEY-8": ("color-and-light-gurney.md",
                 "الظل ليس أسود: له قلب وضوء منعكس وظل انسداد",
                 ("portrait", "landscape", "figure", "still_life")),
    "GURNEY-12": ("color-and-light-gurney.md",
                  "للون ثلاثة أبعاد مستقلة: الصبغة والقيمة والكروما",
                  ("still_life", "landscape")),
    "GURNEY-20": ("color-and-light-gurney.md",
                  "ظلال الألوان المتكاملة", ("portrait", "landscape")),
    "GURNEY-23": ("color-and-light-gurney.md",
                  "خريطة الجاموت: مثلث يحدد ما يجوز",
                  ("portrait", "landscape", "figure", "still_life")),
    # --- White et al., prompt patterns (prompt-patterns-white.md) ---
    "PROMPT-PERSONA": ("prompt-patterns-white.md",
                       "الدور يحدّد الذوق قبل التفاصيل",
                       ("portrait", "landscape", "figure", "still_life")),
    "PROMPT-TEMPLATE": ("prompt-patterns-white.md",
                        "قالب ثابت بخانات بأحرف كبيرة",
                        ("portrait", "landscape", "figure", "still_life")),
    "PROMPT-FACTCHECK": ("prompt-patterns-white.md",
                         "قائمة حقائق قابلة للفحص في نهاية البرومبت",
                         ("portrait", "figure")),
    "PROMPT-REFLECTION": ("prompt-patterns-white.md",
                          "تبرير واحد للزاوية والإضاءة",
                          ("portrait", "landscape", "figure", "still_life")),
    "PROMPT-CONTEXT": ("prompt-patterns-white.md",
                       "قائمتا ضمّن واستبعد صراحة",
                       ("portrait", "landscape", "figure", "still_life")),
    "PROMPT-ALTERNATIVES": ("prompt-patterns-white.md",
                            "بديل واحد قبل تثبيت الاختيار",
                            ("portrait", "landscape", "figure")),
    # --- Google, Prompt Engineering (google-prompt-engineering-guide.md) ---
    "DIRECTOR-RULE-PROMPT-ANATOMY": (
        "google-prompt-engineering-guide.md",
        "البرومبت له تشريح: دور وسياق ثم فعل ثم تكوين ثم صيغة ونسبة أبعاد",
        ("portrait", "landscape", "figure", "still_life")),
    # --- Ahlfors, complex analysis: projection & conformal maps ---
    "AHLFORS-4": ("ahlfors-complex-analysis.md",
                  "الكرة الريمانية والإسقاط المجسّم",
                  ("portrait", "landscape", "figure", "still_life")),
    "AHLFORS-34": ("ahlfors-complex-analysis.md",
                   "التحويلات المطابقة وتحويلات موبيوس",
                   ("portrait", "landscape", "figure", "still_life")),
    # --- Apostol, analysis: Taylor & Fourier ---
    "APOSTOL-13": ("apostol-mathematical-analysis.md",
                   "صيغة تايلور مع الباقي",
                   ("figure", "landscape")),
    "APOSTOL-30": ("apostol-mathematical-analysis.md",
                   "متسلسلات فورييه ومعاملات فورييه ومتفاوتة بسل",
                   ("portrait", "landscape", "figure", "still_life")),
    # --- Stewart, calculus: motion, easing, conics, oscillation ---
    "STEWART-24": ("stewart-calculus-early-transcendentals.md",
                   "المعادلات القابلة للفصل والنمو اللوجستي",
                   ("figure", "landscape")),
    "STEWART-27": ("stewart-calculus-early-transcendentals.md",
                   "القطوع المخروطية والانحراف المركزي",
                   ("landscape", "still_life")),
    "STEWART-34": ("stewart-calculus-early-transcendentals.md",
                   "الدوال المتجهة والانحناء وإطار TNB والحركة",
                   ("figure", "landscape")),
    "STEWART-42": ("stewart-calculus-early-transcendentals.md",
                   "المعاملات غير المحددة وتغيير الوسائط والاهتزازات",
                   ("figure", "landscape")),
    # --- Spivak, manifolds: derivative as a linear map, Jacobian ---
    "SPIVAK-6": ("calculus-on-manifolds-spivak.md",
                 "المشتقة تحويلٌ خطي، لا عدد ولا مصفوفة فحسب",
                 ("portrait", "landscape", "figure", "still_life")),
    "SPIVAK-21": ("calculus-on-manifolds-spivak.md",
                  "تغيير المتغيرات: اضرب في |محدد جاكوبي|",
                  ("landscape", "still_life")),
    # --- Judson, algebra: dihedral symmetry ---
    "JUDSON-12": ("judson-abstract-algebra.md",
                  "الزمرة المتناوبة والزمرة ثنائية السطوح",
                  ("landscape", "figure", "still_life")),
    # --- Burton, number theory: Fibonacci & the golden ratio ---
    "BURTON-36": ("burton-elementary-number-theory.md",
                  "فيبوناتشي والكسور المستمرة وبيل ومبرهنة الأعداد الأولية",
                  ("portrait", "landscape", "figure", "still_life")),
    # --- Axler, linear algebra: polar decomposition & SVD ---
    "AXLER-27": ("axler-linear-algebra-done-right.md",
                 "Polar decomposition and SVD",
                 ("portrait", "landscape", "figure", "still_life")),
    # --- Artin, Galois theory: roots of unity ---
    "ARTIN-35": ("artin-algebra-galois-theory.md",
                 "جذور الوحدة وكثيرات الحدود الدوائرية",
                 ("landscape", "still_life")),
}

# Which rule ids a kind applies, in fixed order (deterministic output).
KIND_RULES = {
    kind: [rid for rid in RULES if kind in RULES[rid][2]]
    for kind in KINDS
}

# Option name -> rule ids it can override (only those in the kind's list
# are recorded as overrides).
_OPTION_RULES = {
    "view": ("CIVARDI-9",),
    "pose": ("CIVARDI-9", "COLLIER-7"),
    "framing": ("CIVARDI-7", "CIVARDI-8"),
    "light": ("CIVARDI-12", "GURNEY-3", "GURNEY-4"),
    "background": ("CIVARDI-11",),
    "palette": ("GURNEY-23", "GURNEY-20"),
    "style": ("COLLIER-2", "COLLIER-5"),
    "mood": ("COLLIER-7",),
    "subject": ("COLLIER-3", "CIVARDI-10"),
    "composition": ("BARGUE-7", "CIVARDI-7"),
}

# ---------------------------------------------------------------------------
# Default shot plans (rule defaults). Portrait defaults are the Collier
# defaults: three-quarter view, side studio light, life-size head and
# shoulders, likeness first, sitter as they usually appear, plain background.
# ---------------------------------------------------------------------------
_DEFAULT_PLANS = {
    "portrait": {
        "view": "three-quarter view",
        "framing": "head and shoulders, life-size, face slightly above "
                   "the centre and off-centre",
        "light": "single soft diffused studio light from the side, "
                 "slightly above",
        "palette": "limited harmonious palette within one gamut triangle: "
                   "warm skin tones against muted greys; warm light makes "
                   "cool shadows",
        "background": "plain dark unobtrusive background that stays "
                      "behind the face",
        "style": "classical oil portrait painting, in the manner of "
                 "John Collier",
        "mood": "calm and dignified, natural expression",
        "subject": "the sitter as they usually appear, in everyday dress",
    },
    "landscape": {
        "view": "eye-level view with a clear foreground, middle ground "
                "and background",
        "framing": "wide framing, horizon placed off-centre, subject on a "
                   "thirds intersection",
        "light": "one lighting plan kept throughout: warm direct sun, "
                 "cool blue sky fill, warm reflected light",
        "palette": "limited harmonious palette within one gamut triangle, "
                   "chosen before the first touch",
        "background": "sky graded from cool blue to warm gold near the "
                      "horizon",
        "style": "observational landscape painting from nature",
        "mood": "quiet and true to the place",
        "composition": "leading lines converge on the subject; lower "
                       "corners slightly darkened",
    },
    "figure": {
        "view": "three-quarter view, full figure, head at the sitter's "
                "eye level, about two metres away",
        "framing": "full figure with the enclosing rectangle fixed first, "
                   "extremes marked before any detail",
        "light": "single soft diffused light from the side, slightly above",
        "palette": "limited harmonious palette within one gamut triangle",
        "background": "plain unobtrusive background",
        "style": "accurate academic figure drawing, built from the general "
                 "to the particular",
        "mood": "calm and dignified, relaxed natural pose",
        "pose": "relaxed natural pose, no violent gesture, no extreme "
                "foreshortening",
    },
    "still_life": {
        "view": "eye-level view, objects arranged in a clear group",
        "framing": "objects fill the frame with breathing room; "
                   "enclosing rectangle fixed first",
        "light": "single soft diffused light from the side, slightly above",
        "palette": "limited harmonious palette within one gamut triangle; "
                   "local value of each object kept distinct from its "
                   "lit value",
        "background": "plain unobtrusive background",
        "style": "observational still-life painting, shadow boundary drawn "
                 "before any modelling",
        "mood": "quiet and studied",
        "composition": "shadow boundary first, then modelling; half-tones "
                       "left as soft transitions",
    },
}

_NEGATIVE_DEFAULT = (
    "caricature, exaggerated features, theatrical pose, violent gesture, "
    "flat black shadows, harsh flash, direct sunlight on the face, busy "
    "patterned background, background competing with the subject, "
    "unrecognizable face, distorted proportions, extra limbs, decorative "
    "excess, dead-centre flat composition"
)

# Critique checks: aspect -> (rule id, expected phrases, contradicting
# phrases, correction phrase for the revised prompt).
# A check passes when an expected phrase is present in the observation,
# fails when a contradicting phrase is present, and is "unknown" when
# neither is present (the observation simply did not cover it).
# Phrases are matched negation-aware: "no caricature" or "never flat
# black" must NOT count as the contradicting phrase "caricature" /
# "flat black" — a negation ("no", "not", "never", "without", "n't")
# just before the phrase voids that occurrence.

_NEGATIONS = ("no ", "not ", "never ", "without ", "n't ")


def _contains_unnegated(text, phrase):
    """True when phrase occurs in text without a negation just before it."""
    start = 0
    while True:
        idx = text.find(phrase, start)
        if idx < 0:
            return False
        before = text[max(0, idx - 12):idx]
        if not any(neg in before for neg in _NEGATIONS):
            return True
        start = idx + len(phrase)


# --- Prompt-anatomy check (Google, Prompt Engineering) ---
# Unlike the image checks in _CHECKS, this one reads the prompt text
# itself (direction["image_prompt"]), not an observation note: a prompt
# has an anatomy — role/context first, then the action, then the
# composition, then the output format and aspect ratio — and it uses
# positive instructions with at most one negative constraint.
_PROMPT_ANATOMY_RULE = "DIRECTOR-RULE-PROMPT-ANATOMY"
_PROMPT_NEGATIVES_RE = re.compile(
    r"\b(?:no|not|never|without|don't|avoid|can't|cannot)\b")
_PROMPT_COMPOSITION_PHRASES = (
    "close-up", "wide shot", "centered", "centered", "full body",
    "full figure", "head and shoulders", "wide framing",
    "off-centre", "off-center", "fills the frame", "fill the frame")
_PROMPT_COMPOSITION_WORDS_RE = re.compile(r"\b(?:left|right)\b")
_PROMPT_ROLE_MARKERS = ("in the manner of", "painting", "drawing",
                        "photograph", "cinematic", "as a ")
_PROMPT_RATIO_TOKENS = ("9:16", "9 : 16", "vertical",
                        "portrait orientation")


def check_prompt_anatomy(prompt):
    """Check a prompt's anatomy (Google rule).

    Returns a dict with ``status`` ("pass"/"fail"), ``missing`` (the
    layers that are absent, named), ``negatives`` (count of negative
    constraints found) and ``note`` (one-line human-readable summary).
    """
    text = str(prompt).casefold()
    missing = []
    first_sentence = text.split(".")[0]
    if not any(m in first_sentence for m in _PROMPT_ROLE_MARKERS):
        missing.append("role/context clause before the action")
    if not any(t in text for t in _PROMPT_RATIO_TOKENS):
        missing.append("explicit aspect ratio (9:16 vertical)")
    if (not any(p in text for p in _PROMPT_COMPOSITION_PHRASES)
            and not _PROMPT_COMPOSITION_WORDS_RE.search(text)):
        missing.append("concrete composition (framing/placement)")
    negatives = len(_PROMPT_NEGATIVES_RE.findall(text))
    if negatives > 1:
        missing.append("at most one negative constraint "
                       "(found %d)" % negatives)
    if missing:
        return {"status": "fail", "missing": missing,
                "negatives": negatives,
                "note": "prompt anatomy incomplete: " + "; ".join(missing)}
    return {"status": "pass", "missing": [], "negatives": negatives,
            "note": "prompt anatomy complete: role/context, aspect ratio, "
                    "composition, at most one negative constraint"}


_CHECKS = {
    "likeness": (
        "COLLIER-1",
        ("recognizable", "faithful likeness", "true to the sitter",
         "matches the sitter"),
        ("unrecognizable", "does not resemble", "wrong face",
         "different person"),
        "the face must be an exact recognizable likeness of the reference "
        "person; keep every distinctive feature true to the sitter",
    ),
    "character": (
        "COLLIER-2",
        ("character kept", "distinctive features kept",
         "personality visible"),
        ("character sacrificed", "features smoothed away",
         "generic pretty face"),
        "keep the sitter's distinctive features and character; never "
        "sacrifice them for a prettier arrangement",
    ),
    "usual_appearance": (
        "COLLIER-3",
        ("as usual", "everyday", "as they usually appear",
         "usual clothes", "grey shirt"),
        ("costume", "theatrical dress", "unfamiliar clothes",
         "dressed up as someone else"),
        "show the sitter as they usually appear, in their everyday dress",
    ),
    "caricature": (
        "COLLIER-5",
        ("no caricature", "no exaggeration", "natural proportions",
         "faithful proportions"),
        ("exaggerated", "caricature", "distorted features"),
        "strictly no caricature and no exaggeration of any feature; "
        "faithful proportions only",
    ),
    "dignity": (
        "COLLIER-7",
        ("calm", "dignified", "natural expression", "relaxed"),
        ("grimacing", "theatrical", "violent gesture",
         "exaggerated expression"),
        "calm and dignified: no violent gesture, no twisted pose, no "
        "forced expression",
    ),
    "framing": (
        "CIVARDI-8",
        ("above centre", "above center", "off-centre", "off-center"),
        ("dead centre", "dead center", "nailed to the centre"),
        "place the face slightly above the centre and off-centre, never "
        "nailed to the geometric centre",
    ),
    "view": (
        "CIVARDI-9",
        ("three-quarter", "three quarter"),
        ("frontal", "front view", "full profile", "profile view"),
        "strictly three-quarter view: head turned three-quarters, not "
        "frontal and not profile",
    ),
    "background": (
        "CIVARDI-11",
        ("plain", "simple", "unobtrusive", "empty background"),
        ("busy", "patterned", "cluttered",
         "objects in the background"),
        "plain unobtrusive background, completely empty, no pattern and "
        "no objects; it must never compete with the subject",
    ),
    "light": (
        "CIVARDI-12",
        ("single soft", "soft diffused", "side light", "from the side"),
        ("harsh", "flash", "direct sunlight", "multiple lights",
         "front light"),
        "single soft diffused light from the side, slightly above; no "
        "flash, no harsh direct light",
    ),
    "value_separation": (
        "GURNEY-7",
        ("clear value separation", "five-step", "clear light-shadow"),
        ("flat values", "light and shadow merge", "no separation"),
        "keep a clear five-step value gap between the lit side and the "
        "shadow side; never let their values overlap",
    ),
    "shadow": (
        "GURNEY-8",
        ("transparent shadow", "shadows transparent", "reflected light",
         "reflected light in shadow", "soft shadow"),
        ("flat black", "solid black shadow", "pitch black"),
        "shadows are transparent with reflected light and an occlusion "
        "shadow at contact; never a flat black mass",
    ),
    "gamut": (
        "GURNEY-23",
        ("limited palette", "harmonious", "within gamut"),
        ("clashing colours", "clashing colors", "random colours",
         "oversaturated"),
        "keep every colour inside one gamut triangle; a limited "
        "harmonious palette chosen before the first touch",
    ),
    "one_light_plan": (
        "GURNEY-3",
        ("one lighting plan", "single light scheme",
         "one light plan"),
        ("mixed lighting", "conflicting lights", "two light plans"),
        "one lighting plan only, kept throughout the whole picture",
    ),
    "shadow_boundary": (
        "BARGUE-14",
        ("shadow boundary", "clear shadow edge"),
        ("no shadow boundary", "modelled before shadow"),
        "draw the shadow boundary before any modelling; it is the most "
        "important edge after the outline",
    ),
    # --- White et al., prompt patterns (observation notes describe the
    # prompt the direction issued, e.g. "prompt states role as ...") ---
    "prompt_role": (
        "PROMPT-PERSONA",
        ("as a classical portrait painter", "as a cinematographer",
         "act as a", "in the role of"),
        ("no role", "generic style", "any style"),
        "state one explicit artistic role at the start of the prompt; "
        "the role sets taste, light and composition",
    ),
    "prompt_template": (
        "PROMPT-TEMPLATE",
        ("composition:", "light:", "background:", "pose:"),
        ("no template", "free-form paragraph", "missing background"),
        "rewrite the prompt into the fixed template COMPOSITION / LIGHT / "
        "POSE / BACKGROUND / STYLE with every slot filled",
    ),
    "prompt_factcheck": (
        "PROMPT-FACTCHECK",
        ("fact check", "check the proportions", "verify the"),
        ("no facts to check", "unchecked details"),
        "append a short checkable fact list (proportions, fingers, light "
        "direction, clothing colours) to verify the image against",
    ),
    "prompt_reflection": (
        "PROMPT-REFLECTION",
        ("because the light", "chosen because",
         "this angle works because"),
        ("no reason given", "arbitrary choice"),
        "add one sentence justifying the chosen angle and lighting",
    ),
    "prompt_context": (
        "PROMPT-CONTEXT",
        ("include:", "exclude:", "no third character",
         "no text in the image"),
        ("extra character", "text in the image", "unwanted object"),
        "add explicit include/exclude lists; exclude any third character "
        "and any text inside the image",
    ),
    "prompt_alternatives": (
        "PROMPT-ALTERNATIVES",
        ("alternative:", "instead of", "compared with"),
        ("only option", "no alternative considered"),
        "consider at least one alternative angle or lighting setup and "
        "compare it briefly before fixing the choice",
    ),
    # --- Google, prompt anatomy: checked against the prompt text itself
    # (see check_prompt_anatomy), not against an observation note. The
    # expected/contradicting slots are unused; the fix is what critique
    # appends when the prompt fails its anatomy. ---
    "prompt_anatomy": (
        "DIRECTOR-RULE-PROMPT-ANATOMY",
        (),
        (),
        "rewrite the prompt in layers — role/context first, then the "
        "action with the subject, then the composition, then the output "
        "format and aspect ratio (9:16 vertical); use positive "
        "instructions and keep at most one negative constraint",
    ),
    # --- Math/physics checks (not in portrait: its conforming test
    # requires every check to pass, and these need their own notes) ---
    "golden_ratio": (
        "BURTON-36",
        ("golden ratio", "golden-ratio", "0.618", "phi division",
         "thirds"),
        ("dead centre", "dead center", "random placement",
         "no composition", "subject at the edge"),
        "place the subject at a golden-ratio division (0.618) of the "
        "frame, never dead centre and never at a random edge",
    ),
    "motion_curve": (
        "STEWART-34",
        ("smooth curve", "curved path", "logistic ease",
         "smooth motion", "ease in-out", "ease-in-out"),
        ("jerky", "linear motion", "sudden jump", "teleport",
         "abrupt stop"),
        "motion must run on a smooth vector curve with a logistic ease "
        "(slow start, fast middle, slow landing) and damped sway; no "
        "jerky linear jumps",
    ),
    "symmetry": (
        "JUDSON-12",
        ("symmetric", "mirror symmetry", "dihedral",
         "balanced symmetry", "evenly spaced"),
        ("lopsided", "broken symmetry", "accidental asymmetry"),
        "symmetric groups follow dihedral symmetry (rotation plus "
        "mirror) with evenly spaced elements; no accidental lopsided "
        "asymmetry",
    ),
}

# Which check aspects apply to each kind.
KIND_CHECKS = {
    "portrait": ("likeness", "character", "usual_appearance", "caricature",
                 "dignity", "framing", "view", "background", "light",
                 "value_separation", "shadow", "gamut",
                 "prompt_role", "prompt_template", "prompt_factcheck",
                 "prompt_reflection", "prompt_context",
                 "prompt_alternatives", "prompt_anatomy"),
    "landscape": ("one_light_plan", "value_separation", "shadow", "gamut",
                  "shadow_boundary", "golden_ratio", "motion_curve",
                  "symmetry",
                  "prompt_role", "prompt_template", "prompt_reflection",
                  "prompt_context", "prompt_alternatives",
                  "prompt_anatomy"),
    "figure": ("caricature", "dignity", "view", "light",
               "value_separation", "shadow", "gamut", "shadow_boundary",
               "golden_ratio", "motion_curve", "symmetry",
               "prompt_role", "prompt_template", "prompt_factcheck",
               "prompt_reflection", "prompt_context",
               "prompt_alternatives", "prompt_anatomy"),
    "still_life": ("light", "value_separation", "shadow", "gamut",
                   "shadow_boundary", "golden_ratio", "symmetry",
                   "prompt_role", "prompt_template", "prompt_reflection",
                   "prompt_context", "prompt_anatomy"),
}


def _clean_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("brief/option must be a non-empty string")
    return " ".join(value.split())


def _build_prompt(kind, brief, plan):
    """Compose the image prompt from the brief + the shot plan."""
    if kind == "portrait":
        body = (
            "{style}: a faithful, recognizable likeness of {brief}, "
            "{subject}, {framing}, in {view}, {mood}. "
            "{light}, with a clear five-step value separation between "
            "light and shadow; shadows transparent with reflected light. "
            "{background}. {palette}."
        ).format(style=plan["style"], brief=brief, subject=plan["subject"],
                 framing=plan["framing"], view=plan["view"],
                 mood=plan["mood"], light=plan["light"],
                 background=plan["background"], palette=plan["palette"])
        body += (" Physics of the picture: the projection is locally a "
                 "linear map, so straight lines stay straight near the "
                 "face; detail is sharp on the eyes and falls off like "
                 "the high Fourier modes elsewhere; the subject sits at "
                 "a golden-ratio division of the frame.")
    elif kind == "landscape":
        body = (
            "{style}: {brief}, {framing}. {light}. {palette}. "
            "{background}. {composition}. {mood}."
        ).format(style=plan["style"], brief=brief,
                 framing=plan["framing"], light=plan["light"],
                 palette=plan["palette"], background=plan["background"],
                 composition=plan["composition"], mood=plan["mood"])
        body += (" Physics of the picture: a stereographic projection - "
                 "parallels converge on vanishing points on the "
                 "eye-level horizon, circles appear as ellipses, "
                 "foreground areas are magnified and background areas "
                 "compressed by the Jacobian; the subject sits at a "
                 "golden-ratio division; symmetric masses follow "
                 "dihedral symmetry.")
    elif kind == "figure":
        body = (
            "{style}: {brief}, {pose}, {framing}, in {view}. "
            "{light}, with a clear five-step value separation between "
            "light and shadow; shadows transparent with reflected light. "
            "{background}. {palette}. {mood}."
        ).format(style=plan["style"], brief=brief, pose=plan["pose"],
                 framing=plan["framing"], view=plan["view"],
                 light=plan["light"], background=plan["background"],
                 palette=plan["palette"], mood=plan["mood"])
        body += (" Physics of the picture: motion runs on a smooth "
                 "vector curve whose curvature sets the turn, "
                 "acceleration splitting into a tangential part that "
                 "changes speed and a normal part that changes "
                 "direction; ease follows a logistic S-curve and sway "
                 "is a damped spring oscillation that settles; the pose "
                 "is placed at a golden-ratio division.")
    else:  # still_life
        body = (
            "{style}: {brief}, {framing}, {view}. {light}. {palette}. "
            "{background}. {composition}. {mood}."
        ).format(style=plan["style"], brief=brief,
                 framing=plan["framing"], view=plan["view"],
                 light=plan["light"], palette=plan["palette"],
                 background=plan["background"],
                 composition=plan["composition"], mood=plan["mood"])
        body += (" Physics of the picture: symmetric groups follow "
                 "dihedral symmetry and circular arrangements are "
                 "spaced evenly like roots of unity on the unit circle; "
                 "local angles are preserved (conformal), circles map "
                 "to circles; areas scale by the Jacobian; the group "
                 "sits at a golden-ratio division.")
    # Format is part of the prompt itself (Google anatomy rule): every
    # prompt the Pen writes states its output format and aspect ratio.
    body += " Format: 9:16 vertical (1080×1920)."
    return body


def direct(brief, kind="portrait", **options):
    """Direct an image: write the generation prompt from the lesson rules.

    ``brief`` is a short description of the subject (e.g. "a man in his
    everyday grey shirt"). ``kind`` is one of portrait / landscape /
    figure / still_life. Any shot-plan option (view, framing, light,
    palette, background, style, mood, subject, pose, composition) may be
    overridden; each override is recorded in ``overrides`` with the rule
    ids it touches, so a rule is never broken silently.

    Returns a dict with ``kind``, ``brief``, ``shot_plan``, ``image_prompt``,
    ``negative_prompt``, ``rules_applied`` and ``overrides``.
    """
    if kind not in KINDS:
        raise ValueError("kind must be one of: " + ", ".join(KINDS))
    brief = _clean_text(brief)

    allowed = set(_DEFAULT_PLANS[kind])
    unknown = sorted(set(options) - allowed)
    if unknown:
        raise ValueError("unknown option(s) for kind %r: %s"
                         % (kind, ", ".join(unknown)))

    plan = dict(_DEFAULT_PLANS[kind])
    overrides = []
    for name in sorted(options):
        value = _clean_text(options[name])
        plan[name] = value
        touched = [rid for rid in _OPTION_RULES.get(name, ())
                   if rid in KIND_RULES[kind]]
        overrides.append({
            "option": name,
            "value": value,
            "rules_touched": touched,
            "note": ("overrides rule default %s" % ", ".join(touched)
                     if touched else "no lesson rule attached"),
        })

    return {
        "kind": kind,
        "brief": brief,
        "shot_plan": plan,
        "image_prompt": _build_prompt(kind, brief, plan),
        "negative_prompt": _NEGATIVE_DEFAULT,
        "rules_applied": list(KIND_RULES[kind]),
        "overrides": overrides,
    }


def critique(observations, direction):
    """Critique a generated image against the direction's rules.

    ``observations`` is a dict of aspect -> short text note, supplied by
    the calling agent who can see the image (the Pen cannot see images
    itself). Keys are the aspect names of the kind's checks, e.g. for a
    portrait: likeness, view, light, background, caricature, shadow.
    ``direction`` is a dict previously returned by ``direct``.

    Returns ``verdict`` ("pass" / "revise"), a list of rule ``checks``
    (rule id, aspect, status pass/fail/unknown, note), and a
    ``revised_prompt`` (None when the verdict is pass; otherwise the
    original prompt plus a Corrections block that only addresses the
    failing rules — passing parts stay byte-identical).
    """
    if not isinstance(direction, dict) or "kind" not in direction:
        raise ValueError("direction must be a dict returned by direct()")
    if not isinstance(observations, dict):
        raise ValueError("observations must be a dict of aspect -> note")
    kind = direction["kind"]
    if kind not in KINDS:
        raise ValueError("unknown kind in direction: %r" % (kind,))

    checks = []
    failed = []
    plan = direction.get("shot_plan") or {}
    for aspect in KIND_CHECKS[kind]:
        rule_id, expected, contradicts, _fix = _CHECKS[aspect]
        # The view check is plan-aware: it compares the observed view with
        # the view the direction actually asked for (which may itself be an
        # approved override of the three-quarter default, CIVARDI-9).
        if aspect == "view":
            planned = str(plan.get("view", "")).casefold()
            if "front" in planned:
                expected, contradicts = (("front", "frontal"),
                                         ("three-quarter", "three quarter",
                                          "profile"))
            elif "profile" in planned:
                expected, contradicts = (("profile",),
                                         ("three-quarter", "three quarter",
                                          "frontal", "front view"))
        # The prompt-anatomy check reads the prompt text itself, not an
        # observation note (Google rule): role/context, aspect ratio,
        # composition, at most one negative constraint.
        if aspect == "prompt_anatomy":
            anatomy = check_prompt_anatomy(
                direction.get("image_prompt") or "")
            if anatomy["status"] == "fail":
                checks.append({"rule": _PROMPT_ANATOMY_RULE,
                               "aspect": aspect, "status": "fail",
                               "note": "prompt violates the rule: %s"
                                       % anatomy["note"]})
                failed.append(aspect)
            else:
                checks.append({"rule": _PROMPT_ANATOMY_RULE,
                               "aspect": aspect, "status": "pass",
                               "note": anatomy["note"]})
            continue
        note = observations.get(aspect)
        if note is None or not str(note).strip():
            checks.append({"rule": rule_id, "aspect": aspect,
                           "status": "unknown",
                           "note": "not observed; no note supplied"})
            continue
        text = str(note).casefold()
        if any(_contains_unnegated(text, word) for word in contradicts):
            checks.append({"rule": rule_id, "aspect": aspect,
                           "status": "fail",
                           "note": "observation contradicts the rule: %s"
                                   % str(note).strip()})
            failed.append(aspect)
        elif any(_contains_unnegated(text, word) for word in expected):
            checks.append({"rule": rule_id, "aspect": aspect,
                           "status": "pass",
                           "note": "observation matches the rule: %s"
                                   % str(note).strip()})
        else:
            checks.append({"rule": rule_id, "aspect": aspect,
                           "status": "unknown",
                           "note": "observation does not settle the rule: %s"
                                   % str(note).strip()})

    if not failed:
        return {"verdict": "pass", "checks": checks,
                "revised_prompt": None, "failed_aspects": []}

    corrections = []
    for aspect in failed:
        rule_id, _e, _c, fix = _CHECKS[aspect]
        corrections.append("[%s] %s." % (rule_id, fix))
    revised = (direction["image_prompt"]
               + "\n\nCorrections (previous attempt failed these rules): "
               + " ".join(corrections))
    return {"verdict": "revise", "checks": checks,
            "revised_prompt": revised, "failed_aspects": list(failed)}
