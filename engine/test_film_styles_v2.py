"""Tests for film_styles taxonomy / backdrops / registry (v2 additions).

Run: python3 -m pytest test_film_styles_v2.py
or: python3 test_film_styles_v2.py
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_styles import (  # noqa: E402
    BACKDROPS, CARD_FIDELITY_MIN, CARD_INPUT_TYPES, DRAWN_STYLES,
    GOLDEN_PRESET, DAY_PRESET, LOOK_SPECS, SEMANTIC_VOCABULARY,
    STYLES, TAXONOMY_CARD_COUNT, THEME_FRAMES, apply_registered_style,
    apply_style, backdrop_params, card_fidelity_ok, drawn_style_params,
    frame_image, get_registered_style, list_registered_styles,
    look_preset, look_spec, register_style, render_backdrop,
    riso_check, riso_plan, riso_render, taxonomy_index,
    taxonomy_lookup, theme_frame, _test_image,
)


def _cards():
    return [
        {"slug": "hero-rise", "input_type": "文",
         "semantics": ["hook", "story"], "energy": 3},
        {"slug": "data-count", "input_type": "文",
         "semantics": ["data", "number"], "energy": 2},
        {"slug": "photo-pan", "input_type": "图",
         "semantics": ["setting"], "energy": 1},
    ]


def test_taxonomy_capacity_and_filters():
    idx = taxonomy_index(_cards())
    assert idx["capacity"] == TAXONOMY_CARD_COUNT == 108
    assert idx["registered"] == 3
    assert idx["input_types"] == list(CARD_INPUT_TYPES)
    assert len(idx["input_types"]) == 6
    assert len(idx["semantics"]) == 26
    assert len(SEMANTIC_VOCABULARY) == 26


def test_taxonomy_lookup_two_filter():
    idx = taxonomy_index(_cards())
    assert taxonomy_lookup(idx, "文", "hook") == ["hero-rise"]
    assert taxonomy_lookup(idx, "文", "data") == ["data-count"]
    assert taxonomy_lookup(idx, "图", "setting") == ["photo-pan"]
    assert taxonomy_lookup(idx, "图", "hook") == []


def test_taxonomy_rejects_unknown_input_type_and_semantic():
    try:
        taxonomy_index([{"slug": "x", "input_type": "nope",
                         "semantics": ["hook"]}])
    except ValueError:
        pass
    else:
        raise AssertionError("unknown input type accepted")
    try:
        taxonomy_index([{"slug": "x", "input_type": "文",
                         "semantics": ["not-a-word"]}])
    except ValueError:
        pass
    else:
        raise AssertionError("unknown semantic accepted")


def test_card_fidelity_threshold():
    assert CARD_FIDELITY_MIN == 0.55
    assert card_fidelity_ok(0.55) is True
    assert card_fidelity_ok(0.9) is True
    assert card_fidelity_ok(0.54) is False


def test_twelve_backdrops_six_light_six_dark():
    assert len(BACKDROPS) == 12
    light = [n for n, p in BACKDROPS.items() if p["mode"] == "light"]
    dark = [n for n, p in BACKDROPS.items() if p["mode"] == "dark"]
    assert len(light) == 6 and len(dark) == 6
    assert "pastel-mesh-flow" in light
    assert "mesh-flow-dark" in dark


def test_render_backdrop_deterministic_and_sized():
    a = render_backdrop("pastel-mesh-flow", 0.0, (120, 80))
    b = render_backdrop("pastel-mesh-flow", 0.0, (120, 80))
    assert a.size == (120, 80) and a.mode == "RGB"
    assert np.array_equal(np.asarray(a), np.asarray(b))
    c = render_backdrop("pastel-mesh-flow", 5.0, (120, 80))
    assert not np.array_equal(np.asarray(a), np.asarray(c))


def test_render_backdrop_dark_differs_from_light():
    light = np.asarray(render_backdrop("pastel-mesh-flow", 0.0, (60, 40)),
                       dtype=float).mean()
    dark = np.asarray(render_backdrop("mesh-flow-dark", 0.0, (60, 40)),
                      dtype=float).mean()
    assert light > dark


def test_backdrop_params_unknown_raises():
    try:
        backdrop_params("no-such-backdrop")
    except KeyError:
        return
    raise AssertionError("unknown backdrop accepted")


def test_day_and_golden_presets():
    day = look_preset("day")
    assert day["sun_elevation_deg"] == 55.0
    assert day["colour_temp_k"] == 5600
    assert day["key_intensity"] == 1.0
    golden = look_preset("golden")
    assert golden["sun_elevation_deg"] == 8.0
    assert golden["colour_temp_k"] == 3200
    assert golden["warmth"] == 0.35
    assert golden["sun_elevation_deg"] < day["sun_elevation_deg"]
    assert golden["colour_temp_k"] < day["colour_temp_k"]


def test_look_specs_c_b_gilt():
    assert set(LOOK_SPECS) == {"C", "B", "gilt"}
    assert look_spec("C")["name"] == "clean-glass"
    assert look_spec("B")["contrast"] == 1.25
    assert look_spec("gilt")["highlight"] == (255, 215, 130)
    assert look_spec("gilt")["warmth"] == 0.30


def test_eight_theme_frames():
    assert len(THEME_FRAMES) == 8
    for name in ("retro-browser", "magazine", "35mm-film", "polaroid",
                 "blueprint", "notebook", "postage", "double-hairline"):
        assert name in THEME_FRAMES
    assert theme_frame("polaroid")["chrome"] == "thick-bottom"
    assert theme_frame("35mm-film")["matte"] == (20, 20, 22)


def test_frame_image_grows_by_border():
    img = Image.new("RGB", (100, 60), (200, 100, 50))
    out = frame_image(img, "magazine")  # border 24, caption strip 64
    assert out.size == (100 + 48, 60 + 48 + 64)
    assert out.mode == "RGB"
    polaroid = frame_image(img, "polaroid")  # border 28, thick bottom 96
    assert polaroid.size == (100 + 56, 60 + 56 + 96)


def test_seven_drawn_styles():
    assert len(DRAWN_STYLES) == 7
    for name in ("cut-paper", "crosshatch", "riso", "sketchbook",
                 "math", "pixel", "isometric"):
        assert name in DRAWN_STYLES
    assert drawn_style_params("pixel")["pixel_size"] == 8
    assert drawn_style_params("riso")["misregister_px"] == 2
    assert drawn_style_params("isometric")["angle_deg"] == 30.0
    assert drawn_style_params("crosshatch")["angles_deg"] == (0, 45, 90, 135)


def test_registry_seeded_with_image_parameter_backdrop():
    assert "ink_wash" in list_registered_styles("image")
    assert "riso-print" in list_registered_styles("image")
    assert "pixel" in list_registered_styles("parameter")
    assert "backdrop:mesh-flow-dark" in list_registered_styles("backdrop")
    assert len(list_registered_styles()) == 5 + 7 + 12


def test_registry_duplicate_rejected():
    try:
        register_style("ink_wash", "image", {}, None)
    except ValueError:
        return
    raise AssertionError("duplicate style registration accepted")


def test_apply_registered_image_style():
    img = Image.new("RGB", (60, 40), (150, 120, 90))
    out = apply_registered_style("chalkboard", img)
    assert out.size == img.size
    assert not np.array_equal(np.asarray(out), np.asarray(img))


def test_apply_registered_parameter_style_raises():
    img = Image.new("RGB", (60, 40), (150, 120, 90))
    try:
        apply_registered_style("pixel", img)
    except ValueError:
        return
    raise AssertionError("parameter style applied as pixels")


def test_get_registered_style_unknown_raises():
    try:
        get_registered_style("no-such-style")
    except KeyError:
        return
    raise AssertionError("unknown registered style accepted")



# --- Risograph press (riso-windowseat measured spec, MIT, model only) ---

def test_riso_plan_defaults_match_measured_spec():
    plan = riso_plan(size=(1080, 1080))
    assert plan["inks"] == ("fluorescent-pink", "teal")
    assert plan["angles_deg"] == (15.0, 75.0)  # each ink its own angle
    assert plan["misregister_px"] == 2         # crescents 2-3 px
    assert plan["pitch_px"] == 4.5             # halftone ~4-5 px at 1080
    assert plan["paper"] == (242, 236, 222)    # warm cream
    assert plan["seed"] == 7                    # t=0 -> seed 7


def test_riso_plan_pitch_scales_with_width():
    assert riso_plan(size=(540, 540))["pitch_px"] == 2.25
    assert riso_plan(size=(2160, 2160))["pitch_px"] == 9.0


def test_riso_plan_rejects_bad_input():
    for bad in (lambda: riso_plan(inks=("no-such-ink",)),
                lambda: riso_plan(inks=()),
                lambda: riso_plan(inks=("teal", "blue", "riso-black")),
                lambda: riso_plan(size=(0, 100)),
                lambda: riso_plan(misregister_px=5),
                lambda: riso_plan(halftone_px=1.5),
                lambda: riso_plan(t=-1.0)):
        try:
            bad()
        except (KeyError, ValueError):
            continue
        raise AssertionError("riso_plan accepted bad input: %r" % (bad,))


def test_riso_render_deterministic_in_t_not_frame_count():
    img = _test_image((270, 270))
    a = np.asarray(riso_render(img, riso_plan(size=img.size, t=0.0)))
    b = np.asarray(riso_render(img, riso_plan(size=img.size, t=0.0)))
    c = np.asarray(riso_render(img, riso_plan(size=img.size, t=0.5)))
    assert (a == b).all()          # same t -> identical pixels
    assert (a != c).any()          # texture varies in t
    assert a.shape == (270, 270, 3)


def test_riso_render_no_pure_black_and_paper_shows():
    img = _test_image((270, 270))
    out = riso_render(img, riso_plan(size=img.size))
    check = riso_check(out)
    assert check["black_pixels"] == 0
    assert check["darkest"] > 50  # overprint darks, never #000
    assert check["paper_fraction"] > 0.02  # highlights stay paper
    assert check["ok"] is True
    black = Image.new("RGB", (50, 50), (0, 0, 0))
    assert riso_check(black)["ok"] is False


def test_riso_render_misregistration_and_pitch_change_pixels():
    img = _test_image((270, 270))
    base = np.asarray(riso_render(img, riso_plan(size=img.size,
                                                 misregister_px=0)))
    shifted = np.asarray(riso_render(img, riso_plan(size=img.size,
                                                    misregister_px=3)))
    coarse = np.asarray(riso_render(img, riso_plan(size=img.size,
                                                   halftone_px=8.0)))
    assert (base != shifted).any()  # 3 px misregistration moves plate 2
    assert (base != coarse).any()   # coarser halftone changes the dots


def test_riso_render_rejects_wrong_size_plan():
    img = _test_image((270, 270))
    plan = riso_plan(size=(1080, 1080))
    try:
        riso_render(img, plan)
    except ValueError:
        return
    raise AssertionError("riso_render accepted a mismatched plan size")


def test_apply_style_riso_print_wired_in():
    assert "riso-print" in STYLES
    img = _test_image((270, 270))
    out = apply_style("riso-print", img)
    assert out.size == img.size and out.mode == "RGB"
    assert (np.asarray(out) != np.asarray(img)).any()
    assert riso_check(out)["ok"] is True


def test_drawn_style_riso_carries_measured_spec():
    params = drawn_style_params("riso")
    assert params["misregister_px"] == 2
    assert params["halftone_px"] == 4.5
    assert params["screen_angles_deg"] == (15.0, 75.0)
    assert params["paper"] == "warm-cream"
    assert params["no_pure_black"] is True

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
