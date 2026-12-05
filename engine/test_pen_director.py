# -*- coding: utf-8 -*-
"""Tests for pen_director (Director mode).

Runnable with pytest (``python3 -m pytest test_pen_director.py``) or
plain python (``python3 test_pen_director.py``).
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pen_director import (direct, critique, check_prompt_anatomy,  # noqa: E402
                          RULES, KINDS)


def test_portrait_defaults_apply_collier_rules():
    d = direct("a man in his everyday grey shirt")
    assert d["kind"] == "portrait"
    prompt = d["image_prompt"]
    assert "three-quarter" in prompt, prompt
    assert "side" in prompt and "soft" in prompt, prompt
    assert "recognizable likeness" in prompt, prompt
    assert "life-size" in prompt, prompt
    assert "plain dark" in prompt, prompt
    assert "as they usually appear" in prompt, prompt
    for rid in ("COLLIER-1", "COLLIER-3", "CIVARDI-9", "CIVARDI-12",
                "CIVARDI-11", "GURNEY-7", "GURNEY-23"):
        assert rid in d["rules_applied"], rid
    assert d["overrides"] == []
    assert "caricature" in d["negative_prompt"]


def test_overrides_are_recorded_not_silent():
    d = direct("a man in his everyday grey shirt", view="front view",
               background="a busy patterned bazaar wall")
    assert "front view" in d["image_prompt"]
    assert "three-quarter" not in d["image_prompt"]
    by_option = {o["option"]: o for o in d["overrides"]}
    assert "view" in by_option
    assert "CIVARDI-9" in by_option["view"]["rules_touched"]
    assert "background" in by_option
    assert "CIVARDI-11" in by_option["background"]["rules_touched"]
    # The overridden direction still applies the rest of the rules.
    assert "recognizable likeness" in d["image_prompt"]


def test_unknown_kind_and_option_raise():
    try:
        direct("x", kind="sculpture")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown kind must raise ValueError")
    try:
        direct("x", kind="portrait", camera="wide")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown option must raise ValueError")


def test_critique_passes_conforming_observations():
    d = direct("a man in his everyday grey shirt")
    obs = {
        "likeness": "recognizable, faithful likeness of the sitter",
        "character": "distinctive features kept, character kept",
        "usual_appearance": "grey shirt, as usual",
        "caricature": "no exaggeration, natural proportions",
        "dignity": "calm, dignified, natural expression",
        "framing": "face above centre and off-centre",
        "view": "three-quarter view",
        "background": "plain dark, unobtrusive",
        "light": "single soft diffused light from the side",
        "value_separation": "clear value separation, five-step gap",
        "shadow": "transparent shadow with reflected light in shadow",
        "gamut": "limited palette, harmonious, within gamut",
        "prompt_role": "prompt states role as a classical portrait painter",
        "prompt_template": "prompt follows the fixed template: "
                           "composition: light: background: pose: style:",
        "prompt_factcheck": "fact check list appended: proportions, "
                            "fingers, light direction",
        "prompt_reflection": "three-quarter angle chosen because the "
                             "light flatters the sitter",
        "prompt_context": "include: sitter, plain background; exclude: "
                          "no third character, no text in the image",
        "prompt_alternatives": "alternative: frontal view considered "
                               "instead of three-quarter",
    }
    result = critique(obs, d)
    assert result["verdict"] == "pass", result["checks"]
    assert result["revised_prompt"] is None
    assert result["failed_aspects"] == []
    assert all(c["status"] == "pass" for c in result["checks"])


def test_critique_fails_violations_and_revises_only_where_needed():
    d = direct("a man in his everyday grey shirt")
    obs = {
        "likeness": "recognizable, faithful likeness",
        "view": "frontal, front view",
        "background": "busy patterned wall with objects in the background",
        "light": "harsh flash from the front",
        "caricature": "exaggerated nose, caricature-like",
        "shadow": "flat black shadow, solid black mass",
    }
    result = critique(obs, d)
    assert result["verdict"] == "revise", result["checks"]
    failed = set(result["failed_aspects"])
    assert failed == {"view", "background", "light", "caricature",
                      "shadow"}, failed
    revised = result["revised_prompt"]
    # Passing parts stay byte-identical: the revised prompt starts with
    # the original prompt verbatim.
    assert revised.startswith(d["image_prompt"])
    assert len(revised) > len(d["image_prompt"])
    # Only the failing rules appear in the Corrections block.
    corrections = revised[len(d["image_prompt"]):]
    for rid in ("CIVARDI-9", "CIVARDI-11", "CIVARDI-12", "COLLIER-5",
                "GURNEY-8"):
        assert rid in corrections, rid
    for rid in ("COLLIER-1", "GURNEY-7", "GURNEY-23"):
        assert rid not in corrections, rid
    # Unobserved aspects are "unknown", not failures.
    by_aspect = {c["aspect"]: c for c in result["checks"]}
    assert by_aspect["gamut"]["status"] == "unknown"
    assert by_aspect["likeness"]["status"] == "pass"


def test_view_check_follows_approved_override():
    d = direct("a man in his everyday grey shirt", view="front view")
    result = critique({"view": "frontal, front view"}, d)
    by_aspect = {c["aspect"]: c for c in result["checks"]}
    assert by_aspect["view"]["status"] == "pass", result["checks"]
    assert result["verdict"] == "pass"


def test_direct_is_deterministic():
    a = direct("a man in his everyday grey shirt", mood="warm and friendly")
    b = direct("a man in his everyday grey shirt", mood="warm and friendly")
    assert a == b
    c1 = critique({"view": "frontal, front view"}, a)
    c2 = critique({"view": "frontal, front view"}, a)
    assert c1 == c2


def test_landscape_applies_gurney_not_portrait_rules():
    d = direct("a valley at golden hour", kind="landscape")
    assert "one lighting plan" in d["image_prompt"]
    assert "COLLIER-1" not in d["rules_applied"]
    assert "GURNEY-3" in d["rules_applied"]
    assert "GURNEY-23" in d["rules_applied"]
    assert "three-quarter" not in d["image_prompt"]


def test_rules_registry_is_traceable():
    for kind in KINDS:
        assert kind in ("portrait", "landscape", "figure", "still_life")
    for rid, (source, title, kinds) in RULES.items():
        assert source.endswith(".md") and title and kinds


def test_negated_contradiction_does_not_fail():
    # Regression: "no caricature" / "never flat black" must not count as
    # the contradicting phrases "caricature" / "flat black".
    d = direct("the owner, a man with curly dark hair", kind="portrait")
    obs = {
        "likeness": "faithful recognizable likeness of the man",
        "view": "three-quarter view",
        "light": "single soft diffused studio light from the side",
        "shadow": "shadows transparent with reflected light, never flat black",
        "background": "plain dark unobtrusive background",
        "caricature": "no caricature, no exaggerated features, faithful proportions",
        "usual_appearance": "everyday grey shirt, as they usually appear",
        "character": "distinctive features kept, personality visible",
        "dignity": "calm and dignified, natural expression",
        "framing": "face above centre and off-centre",
        "value_separation": "clear five-step value separation between light and shadow",
        "gamut": "warm skin tones against muted greys, limited palette",
    }
    c = critique(obs, d)
    by_aspect = {ch["aspect"]: ch["status"] for ch in c["checks"]}
    assert by_aspect["caricature"] == "pass", by_aspect
    assert by_aspect["shadow"] == "pass", by_aspect
    assert c["verdict"] == "pass", c
    assert c["revised_prompt"] is None
    # Positive control: an actual caricature still fails.
    bad = dict(obs)
    bad["caricature"] = "caricature with exaggerated features"
    c2 = critique(bad, d)
    by_aspect2 = {ch["aspect"]: ch["status"] for ch in c2["checks"]}
    assert by_aspect2["caricature"] == "fail", by_aspect2
    assert c2["verdict"] == "revise"


def test_math_physics_rules_are_applied():
    # Math/physics surge (2026-12-03): the Director applies the new
    # rules and the prompts carry their physics sentence.
    d = direct("a valley at golden hour", kind="landscape")
    for rid in ("AHLFORS-4", "AHLFORS-34", "APOSTOL-30", "SPIVAK-6",
                "SPIVAK-21", "JUDSON-12", "BURTON-36", "ARTIN-35"):
        assert rid in d["rules_applied"], rid
    assert "stereographic projection" in d["image_prompt"]
    assert "golden-ratio" in d["image_prompt"]
    assert "vanishing points" in d["image_prompt"]
    f = direct("a dancer mid-leap", kind="figure")
    for rid in ("STEWART-34", "STEWART-24", "STEWART-42", "APOSTOL-13",
                "BURTON-36"):
        assert rid in f["rules_applied"], rid
    assert "logistic S-curve" in f["image_prompt"]
    assert "curvature" in f["image_prompt"]
    s = direct("a bowl of fruit on a table", kind="still_life")
    assert "STEWART-27" in s["rules_applied"]
    assert "roots of unity" in s["image_prompt"]
    p = direct("a man in his everyday grey shirt")
    assert "BURTON-36" in p["rules_applied"]
    assert "golden-ratio" in p["image_prompt"]


def test_math_physics_critique_checks():
    d = direct("a valley at golden hour", kind="landscape")
    ok = critique({
        "golden_ratio": "subject at the golden ratio, 0.618 division",
        "motion_curve": "smooth curved camera path, logistic ease",
        "symmetry": "mirror symmetry, evenly spaced trees",
    }, d)
    by_aspect = {c["aspect"]: c["status"] for c in ok["checks"]}
    assert by_aspect["golden_ratio"] == "pass", by_aspect
    assert by_aspect["motion_curve"] == "pass", by_aspect
    assert by_aspect["symmetry"] == "pass", by_aspect
    bad = critique({
        "golden_ratio": "subject dead centre, random placement",
        "motion_curve": "jerky linear motion with a sudden jump",
        "symmetry": "lopsided, broken symmetry",
    }, d)
    assert bad["verdict"] == "revise"
    assert set(bad["failed_aspects"]) == {
        "golden_ratio", "motion_curve", "symmetry"}
    corrections = bad["revised_prompt"][len(d["image_prompt"]):]
    for rid in ("BURTON-36", "STEWART-34", "JUDSON-12"):
        assert rid in corrections, rid


def test_portrait_conforming_observations_still_pass_with_math_rules():
    # Design guard: portrait applies the new math rules and the prompt
    # rules (White patterns + Google anatomy); the conforming
    # observations now cover the prompt aspects too, so the pass holds.
    d = direct("a man in his everyday grey shirt")
    assert "AHLFORS-34" in d["rules_applied"]
    assert "APOSTOL-30" in d["rules_applied"]
    assert "PROMPT-PERSONA" in d["rules_applied"]
    assert "DIRECTOR-RULE-PROMPT-ANATOMY" in d["rules_applied"]
    obs = {
        "likeness": "recognizable, faithful likeness of the sitter",
        "character": "distinctive features kept, character kept",
        "usual_appearance": "grey shirt, as usual",
        "caricature": "no exaggeration, natural proportions",
        "dignity": "calm, dignified, natural expression",
        "framing": "face above centre and off-centre",
        "view": "three-quarter view",
        "background": "plain dark, unobtrusive",
        "light": "single soft diffused light from the side",
        "value_separation": "clear value separation, five-step gap",
        "shadow": "transparent shadow with reflected light in shadow",
        "gamut": "limited palette, harmonious, within gamut",
        "prompt_role": "prompt states role as a classical portrait painter",
        "prompt_template": "prompt follows the fixed template: "
                           "composition: light: background: pose: style:",
        "prompt_factcheck": "fact check list appended: proportions, "
                            "fingers, light direction",
        "prompt_reflection": "three-quarter angle chosen because the "
                             "light flatters the sitter",
        "prompt_context": "include: sitter, plain background; exclude: "
                          "no third character, no text in the image",
        "prompt_alternatives": "alternative: frontal view considered "
                               "instead of three-quarter",
    }
    result = critique(obs, d)
    assert result["verdict"] == "pass", result["checks"]
    assert all(c["status"] == "pass" for c in result["checks"])


def test_director_prompt_patterns():
    # White et al., prompt patterns (2026-12-05): the six pattern rules
    # are registered and their six checks pass on conforming notes and
    # fail on violating notes.
    d = direct("a girl with a long braid standing in the rain")
    for rid in ("PROMPT-PERSONA", "PROMPT-TEMPLATE", "PROMPT-FACTCHECK",
                "PROMPT-REFLECTION", "PROMPT-CONTEXT", "PROMPT-ALTERNATIVES"):
        assert rid in d["rules_applied"], rid
    ok = critique({
        "prompt_role": "prompt states role as a classical portrait painter",
        "prompt_template": "prompt follows the fixed template: "
                           "composition: light: background: pose: style:",
        "prompt_factcheck": "fact check list appended: proportions, "
                            "fingers, light direction",
        "prompt_reflection": "three-quarter angle chosen because the "
                             "light flatters the sitter",
        "prompt_context": "include: sitter, plain background; exclude: "
                          "no third character, no text in the image",
        "prompt_alternatives": "alternative: frontal view considered "
                               "instead of three-quarter",
    }, d)
    by_aspect = {c["aspect"]: c["status"] for c in ok["checks"]}
    for aspect in ("prompt_role", "prompt_template", "prompt_factcheck",
                   "prompt_reflection", "prompt_context",
                   "prompt_alternatives"):
        assert by_aspect[aspect] == "pass", (aspect, by_aspect)
    assert ok["verdict"] == "pass", ok["checks"]
    bad = critique({
        "prompt_role": "generic style, no role stated",
        "prompt_context": "extra character in the background, "
                          "text in the image",
    }, d)
    assert bad["verdict"] == "revise"
    assert set(bad["failed_aspects"]) == {"prompt_role", "prompt_context"}


def test_director_prompt_anatomy_layers():
    # Google, Prompt Engineering (2026-12-05): direct() writes prompts
    # with a role/context, an explicit aspect ratio, a composition token
    # and at most one negative constraint.
    d = direct("a girl with a long braid standing in the rain")
    assert "DIRECTOR-RULE-PROMPT-ANATOMY" in d["rules_applied"]
    prompt = d["image_prompt"]
    assert "9:16" in prompt, prompt
    anatomy = check_prompt_anatomy(prompt)
    assert anatomy["status"] == "pass", anatomy
    assert anatomy["negatives"] <= 1


def test_critique_rejects_prompt_without_aspect_ratio():
    direction = {"kind": "portrait",
                 "image_prompt": "a classical oil portrait painting of a "
                                 "girl with a long braid, head and "
                                 "shoulders, three-quarter view",
                 "shot_plan": {"view": "three-quarter view"}}
    result = critique({}, direction)
    by_aspect = {c["aspect"]: c for c in result["checks"]}
    assert by_aspect["prompt_anatomy"]["status"] == "fail"
    assert "aspect ratio" in by_aspect["prompt_anatomy"]["note"]
    assert result["verdict"] == "revise"
    assert "DIRECTOR-RULE-PROMPT-ANATOMY" in result["revised_prompt"]


def test_critique_rejects_two_negative_constraints():
    direction = {"kind": "portrait",
                 "image_prompt": "a classical oil portrait painting, 9:16 "
                                 "vertical, head and shoulders, no rain, "
                                 "without text",
                 "shot_plan": {"view": "three-quarter view"}}
    result = critique({}, direction)
    by_aspect = {c["aspect"]: c for c in result["checks"]}
    assert by_aspect["prompt_anatomy"]["status"] == "fail"
    assert "negative constraint" in by_aspect["prompt_anatomy"]["note"]


_TESTS = [v for k, v in sorted(globals().items())
          if k.startswith("test_") and callable(v)]


if __name__ == "__main__":
    failed = 0
    for test in _TESTS:
        try:
            test()
        except Exception as exc:  # noqa: BLE001 - report and continue
            failed += 1
            print("FAIL %s: %s" % (test.__name__, exc))
        else:
            print("PASS %s" % test.__name__)
    print("%d passed, %d failed" % (len(_TESTS) - failed, failed))
    sys.exit(1 if failed else 0)
