"""Tests for film_composite ink / composer / alpha-cutout (v2).

Run: python3 -m pytest test_film_composite_v2.py
or: python3 test_film_composite_v2.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_composite import (  # noqa: E402
    BLOOM_STRENGTH, COMPOSER_ORDER, GRAIN_ENABLED,
    INK_WIDTH_FAR_PX, INK_WIDTH_NEAR_PX, STACKED_ALPHA,
    composer_pipeline, edge_unmix, ink_width_px, measure_plate,
    stacked_alpha_frame, stacked_alpha_plan, tonemap_neutral,
    chunk_plan, resolution_scale_plan, under_layer_bloom,
    lut_cube_plan, track_mix_plan, proxy_plan, snap_plan,
)


def test_ink_width_near_far_mid():
    assert INK_WIDTH_NEAR_PX == 5.1
    assert INK_WIDTH_FAR_PX == 3.3
    assert ink_width_px(0.0) == 5.1
    assert ink_width_px(1.0) == 3.3
    assert abs(ink_width_px(0.5) - 4.2) < 1e-9
    assert abs(ink_width_px(0.25) - 4.65) < 1e-9
    assert ink_width_px(-1.0) == 5.1  # clamped
    assert ink_width_px(2.0) == 3.3    # clamped


def test_composer_order_and_grain_off():
    assert COMPOSER_ORDER == ("ink", "blur", "bloom", "tonemap-neutral",
                              "grade")
    assert GRAIN_ENABLED is False
    assert BLOOM_STRENGTH == 0.5


def test_tonemap_neutral_is_clamp_only():
    arr = np.array([[[-10.0, 100.0, 300.0]]])
    out = tonemap_neutral(arr)
    assert out.tolist() == [[[0.0, 100.0, 255.0]]]
    mid = np.array([[[128.0, 64.0, 200.0]]])
    assert np.array_equal(tonemap_neutral(mid), mid)  # no curve


def test_composer_pipeline_shape_and_determinism():
    f = np.zeros((40, 60, 3), dtype=np.uint8)
    f[:, :, 0] = np.arange(60, dtype=np.uint8)[None, :]
    f[:, :, 1] = 120
    f[:, :, 2] = 200
    a = composer_pipeline(f)
    b = composer_pipeline(f)
    assert a.shape == f.shape and a.dtype == np.uint8
    assert np.array_equal(a, b)  # deterministic, grain OFF
    assert not np.array_equal(a, f)  # the composer changes the frame


def test_composer_pipeline_preserves_alpha():
    f = np.zeros((20, 20, 4), dtype=np.uint8)
    f[..., :3] = 150
    f[..., 3] = 128
    out = composer_pipeline(f)
    assert out.shape == (20, 20, 4)
    assert np.array_equal(out[..., 3], f[..., 3])


def test_under_layer_bloom_strength():
    frame = np.zeros((20, 20, 3), dtype=np.uint8)
    frame[..., :] = (250, 250, 250)  # bright content -> blooms
    under = np.zeros((20, 20, 3), dtype=np.uint8)
    under[..., :] = (10, 10, 40)     # dark under-layer
    out = under_layer_bloom(frame, under)
    assert out.shape == frame.shape
    # The bright content survives on top of the dark under-layer.
    assert out.astype(float).mean() > 200.0


def test_under_layer_bloom_dark_content_shows_under():
    frame = np.zeros((20, 20, 4), dtype=np.uint8)  # fully transparent
    under = np.zeros((20, 20, 3), dtype=np.uint8)
    under[..., :] = (10, 20, 30)
    out = under_layer_bloom(frame, under)
    assert out.shape == (20, 20, 3)
    assert abs(out[0, 0, 0] - 10) <= 2
    assert abs(out[0, 0, 2] - 30) <= 2


def test_measure_plate_median():
    f = np.zeros((10, 10, 3), dtype=np.uint8)
    f[..., :] = (0, 200, 0)
    assert measure_plate(f) == (0.0, 200.0, 0.0)
    mask = np.zeros((10, 10), dtype=bool)
    mask[:5] = True
    f[5:] = (255, 0, 0)
    assert measure_plate(f, mask) == (0.0, 200.0, 0.0)


def test_edge_unmix_recovers_foreground():
    # Build C from known F, K, a: C = a*F + (1-a)*K, then unmix.
    key = (0.0, 200.0, 0.0)
    f_true = np.full((4, 4, 3), 180, dtype=np.float64)
    alpha = np.full((4, 4), 0.5)
    comp = (0.5 * f_true + 0.5 * np.array(key)).astype(np.uint8)
    recovered = edge_unmix(comp, key, alpha)
    assert np.allclose(recovered.astype(float), f_true, atol=2.0)


def test_edge_unmix_alpha_zero_returns_composite():
    comp = np.full((2, 2, 3), 77, dtype=np.uint8)
    out = edge_unmix(comp, (0, 200, 0), np.zeros((2, 2)))
    assert np.array_equal(out, comp)


def test_stacked_alpha_frame_shape_and_values():
    rgb = np.full((10, 12, 3), 200, dtype=np.uint8)
    alpha = np.full((10, 12), 128, dtype=np.uint8)
    out = stacked_alpha_frame(rgb, alpha)
    assert out.shape == (20, 12, 3)
    assert np.array_equal(out[:10], rgb)
    assert bool(np.all(out[10:] == 128))


def test_stacked_alpha_plan():
    assert STACKED_ALPHA is True
    plan = stacked_alpha_plan(1080, 1920)
    assert plan == {"stacked_alpha": True, "layout": "top-bottom",
                    "width": 1080, "height": 3840,
                    "content_height": 1920, "fps": 24,
                    "plays_in": "Safari"}



def test_chunk_plan_tiles_exactly_with_overlap_warmup():
    plan = chunk_plan(963, 150, overlap_frames=12)  # 32.1s @30fps, 5s chunks
    assert plan["chunk_count"] == 7
    covered = [f for c in plan["chunks"] for f in range(c["start"], c["end"])]
    assert covered == list(range(963))
    assert plan["chunks"][0]["warmup_frames"] == 0
    assert plan["chunks"][1]["read_start"] == 138
    assert plan["peak_frames_held"] == 162


def test_chunk_plan_rejects_bad_overlap():
    for bad in ((100, 0, 0), (100, 10, 10), (0, 10, 0)):
        try:
            chunk_plan(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted {bad}")


def test_resolution_scale_plan_fits_budget_never_upscales():
    plan = resolution_scale_plan(3840, 2160, 1920 * 1080)
    assert plan["fits"] and plan["pixels"] <= 1920 * 1080
    assert plan["width"] % 2 == 0 and plan["height"] % 2 == 0
    assert abs(plan["width"] / plan["height"] - 16 / 9) < 0.01
    small = resolution_scale_plan(640, 360, 1920 * 1080)
    assert (small["width"], small["height"], small["scale"]) == (640, 360, 1.0)
    clamped = resolution_scale_plan(3840, 2160, 1000)
    assert clamped["clamped_to_min_scale"] and not clamped["fits"]


def test_lut_cube_plan_shape_and_blend():
    plan = lut_cube_plan(33, intensity=0.5)
    assert plan["entries"] == 33 ** 3 and plan["order"] == "red-fastest"
    assert not plan["full_grade"] and not plan["identity_at_zero_intensity"]
    assert lut_cube_plan(2, 0)["identity_at_zero_intensity"]
    for bad in ((1, 1.0), (65, 1.0), (33, 1.5)):
        try:
            lut_cube_plan(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted {bad}")


def test_track_mix_solo_silences_others():
    plan = track_mix_plan([
        {"name": "music", "gain": 0.8},
        {"name": "voice", "gain": 1.0, "solo": True},
        {"name": "fx", "mute": True}])
    by = {r["name"]: r for r in plan["tracks"]}
    assert plan["any_solo"] and plan["audible_count"] == 1
    assert by["music"]["effective_gain"] == 0.0 and by["voice"]["audible"]


def test_track_mix_constant_power_pan():
    centre = track_mix_plan([{"name": "a", "gain": 1.0, "pan": 0.0}])["tracks"][0]
    assert abs(centre["left"] ** 2 + centre["right"] ** 2 - 1.0) < 1e-5
    hard = track_mix_plan([{"name": "a", "pan": -1.0}])["tracks"][0]
    assert hard["left"] == 1.0 and hard["right"] == 0.0
    try:
        track_mix_plan([{"name": "a"}, {"name": "a"}])
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate accepted")


def test_proxy_plan_only_above_threshold_export_original():
    big = proxy_plan(3840, 2160)
    assert big["needs_proxy"] and max(big["width"], big["height"]) <= 1920
    assert big["width"] % 2 == 0 and big["height"] % 2 == 0
    assert big["session_only"] and big["export_source"] == "original"
    small = proxy_plan(1080, 1920)
    assert not small["needs_proxy"] and small["scale"] == 1.0


def test_snap_plan_nearest_within_threshold_only():
    targets = {"playhead": 10.0, "marker": 12.0, "edge": 9.6}
    hit = snap_plan(9.8, targets, 0.5)
    assert hit["snapped_to"] == "playhead" and hit["position"] == 10.0
    miss = snap_plan(20.0, targets, 0.5)
    assert miss["snapped_to"] is None and miss["position"] == 20.0


def test_proxy_and_snap_reject_bad_values():
    for fn, args in ((proxy_plan, (0, 100)), (proxy_plan, (100, 100, 0)),
                     (snap_plan, (1.0, {}, -1.0))):
        try:
            fn(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted {args}")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
