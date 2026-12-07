"""Tests for graphics_v27 — the per-feature SVG wrappers and svg_document.

Run: python3 test_graphics_v27.py

Audit 2026-12-07: these wrappers (shape_morph, draw_on, neon_glow, textures,
particles_svg, data_viz, route_map, explainer_diagram, retro_pixel, ui_mock,
brand_reveal) plus svg_document were dead code — nothing called them. The
showcase demo (demo_graphics_v27.py) wires them into a real path; these
tests pin the contract: every wrapper returns a real SVG fragment, renders
deterministically, rejects bad input, and svg_document wraps fragments into
a standalone document that parses as XML.
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from graphics_v27 import (brand_reveal, data_viz, draw_on,
                          explainer_diagram, neon_glow, particles_svg,
                          retro_pixel, route_map, shape_morph, svg_document,
                          textures, ui_mock)

WRAPPERS = [
    ("shape_morph", shape_morph, {}, 1.0),
    ("draw_on", draw_on, {}, 1.0),
    ("neon_glow", neon_glow, {}, 1.0),
    ("textures", textures, {"overlays": ["grain", "paper", "vignette"]}, 0.0),
    ("particles_svg", particles_svg, {}, 1.0),
    ("data_viz", data_viz, {}, 1.0),
    ("route_map", route_map, {}, 2.0),
    ("explainer_diagram", explainer_diagram, {}, 3.0),
    ("retro_pixel", retro_pixel, {}, 1.0),
    ("ui_mock", ui_mock, {}, 1.5),
    ("brand_reveal", brand_reveal, {}, 1.6),
]


def _expect_value_error(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("ValueError not raised")


def test_each_wrapper_returns_svg_fragment():
    for op, fn, params, t in WRAPPERS:
        svg = fn(dict(params), t, 960, 540)
        assert isinstance(svg, str) and svg, f"{op}: empty fragment"
        assert svg.lstrip().startswith("<"), f"{op}: fragment is not markup"
        assert "<g" in svg or "<rect" in svg or "<path" in svg or "<text" in svg, \
            f"{op}: fragment has no drawing element"


def test_textures_off_by_default_returns_empty():
    # Overlays are OFF unless named: the default render is an empty fragment.
    assert textures({}, 0.0, 960, 540) == ""


def test_textures_rejects_unknown_overlay():
    _expect_value_error(lambda: textures({"overlays": ["nope"]}, 0.0, 960, 540))


def test_wrappers_are_deterministic():
    for op, fn, params, t in WRAPPERS:
        first = fn(dict(params), t, 960, 540)
        second = fn(dict(params), t, 960, 540)
        assert first == second, f"{op}: second render differs"


def test_wrapper_rejects_negative_t():
    _expect_value_error(lambda: shape_morph({}, -1.0, 960, 540))


def test_wrapper_rejects_unknown_param():
    _expect_value_error(lambda: shape_morph({"bogus": 1}, 1.0, 960, 540))


def test_neon_glow_param_override_reaches_output():
    svg = neon_glow({"text": "PEN"}, 1.0, 960, 540)
    assert "PEN" in svg


def test_svg_document_wraps_and_parses():
    frag = shape_morph({}, 1.0, 960, 540)
    doc = svg_document(frag, 960, 540)
    root = ET.fromstring(doc)
    assert root.tag.endswith("svg")
    assert root.get("width") == "960" and root.get("height") == "540"
    assert frag in doc


def test_svg_document_background_rect():
    doc = svg_document("<rect/>", 960, 540, background="#ffffff")
    assert 'fill="#ffffff"' in doc
    doc_plain = svg_document("<rect/>", 960, 540)
    assert 'fill="#ffffff"' not in doc_plain


def test_svg_document_rejects_non_string_fragment():
    _expect_value_error(lambda: svg_document(42, 960, 540))


def test_svg_document_rejects_bad_canvas():
    _expect_value_error(lambda: svg_document("<rect/>", 0, 540))
    _expect_value_error(lambda: svg_document("<rect/>", 960, -5))


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
