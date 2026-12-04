"""Living Pen — pixel_fx: مؤثرات Pixel Art خالصة (إعادة تنفيذ من الصفر).

الأفكار مأخوذة من دراسة مستودع patch-gg/pixelfx (MIT) — مؤثرات بكسل
برمجية بلا صور: كل مؤثر دالة صغيرة، لوحتا ألوان (لون + ضوء)، بذرة حتمية،
إحداثيات محلية، وطبقتان (خلف/أمام). هنا نعيد تنفيذ الأفكار نفسها بلغة
القلم الحي: Python + numpy + Pillow، بلا أي كود منسوخ من المستودع.

ما يقدّمه هذا الملف:
* تكميم لوحة ألوان (quantize) مع dithering مرتّب (Bayer) أو Floyd–Steinberg.
* تكبير بكسلات (pixelate) بلا تنعيم.
* جسيمات شرارة/انفجار حتمية البذرة مع جاذبية وارتداد.
* اهتزاز شاشة (screen shake) وإطار صدمة (hit flash + حدّ أبيض).
* توليد إطارات مؤثر كامل (شحنة → وميض → انتشار → تلاشٍ) كصور Pillow.

حتمي: كل عشوائية تأتي من ``numpy.random.default_rng(seed)``.
لا يعتمد على cv2 ولا على librosa ولا على أي حزمة خارج numpy/Pillow.
"""

from __future__ import annotations

import math
import os
import random

import numpy as np
from PIL import Image

__all__ = [
    "PALETTES",
    "quantize_palette",
    "pixelate",
    "bayer_dither",
    "floyd_steinberg",
    "spark_burst_frames",
    "screen_shake",
    "impact_frame",
    "render_hit_effect",
    "palette_ramp",
]

# ---------------------------------------------------------------- لوحات
# كل لوحة تدرّج من الداكن إلى الساطع (كما في pixelfx: palette رامب).
PALETTES = {
    "fire": [(32, 8, 4), (120, 24, 4), (220, 80, 8), (255, 160, 32),
             (255, 220, 120), (255, 246, 220)],
    "ice": [(8, 24, 48), (24, 80, 140), (64, 160, 220), (140, 210, 255),
            (200, 240, 255), (255, 255, 255)],
    "holy": [(40, 32, 8), (140, 120, 40), (220, 190, 90), (255, 230, 150),
             (255, 250, 210), (255, 255, 255)],
    "shadow": [(8, 4, 16), (40, 16, 64), (90, 40, 130), (150, 80, 190),
               (200, 140, 240), (240, 210, 255)],
    "nature": [(8, 32, 8), (24, 96, 24), (64, 150, 48), (140, 200, 80),
               (200, 240, 140), (240, 255, 220)],
    "ember": [(24, 8, 8), (96, 20, 16), (180, 48, 16), (240, 110, 30),
              (255, 180, 80), (255, 240, 200)],
}


def palette_ramp(palette, n):
    """أعد أخذ عيّنات من لوحة بأي طول إلى ``n`` لونًا (استيفاء خطي)."""
    pal = np.asarray(palette, dtype=np.float64)
    if len(pal) == 1:
        return [tuple(int(v) for v in pal[0])] * n
    src = np.linspace(0, len(pal) - 1, n)
    out = []
    for s in src:
        i = int(math.floor(s))
        f = s - i
        if i >= len(pal) - 1:
            out.append(tuple(int(v) for v in pal[-1]))
        else:
            mix = pal[i] * (1 - f) + pal[i + 1] * f
            out.append(tuple(int(round(v)) for v in mix))
    return out


# ---------------------------------------------------------------- تكميم
_BAYER4 = np.array([
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
], dtype=np.float64) / 16.0 - 0.5


def _nearest_palette(arr, palette):
    """لكل بكسل، أقرب لون في اللوحة (مسافة إقليدية في RGB)."""
    pal = np.asarray(palette, dtype=np.float64)
    h, w, _ = arr.shape
    flat = arr.reshape(-1, 3)
    # دفعات لتوفير الذاكرة
    out = np.empty(flat.shape, dtype=np.uint8)
    step = 65536
    for i in range(0, len(flat), step):
        chunk = flat[i:i + step]
        d = ((chunk[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2)
        out[i:i + step] = pal[d.argmin(axis=1)]
    return out.reshape(h, w, 3)


def bayer_dither(img, palette, order=4):
    """تكميم مع dithering مرتّب بمصفوفة Bayer 4×4 (حتمي، بلا ضجيج عشوائي)."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float64)
    h, w, _ = arr.shape
    tile = np.tile(_BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]
    # مدى التمويج = نصف المسافة بين لوني لوحة متجاورين تقريبًا
    spread = 255.0 / max(1, len(palette) - 1) * 0.5
    arr = np.clip(arr + tile[:, :, None] * spread, 0, 255)
    return Image.fromarray(_nearest_palette(arr, palette), "RGB")


def floyd_steinberg(img, palette):
    """تكميم مع نشر خطأ Floyd–Steinberg (أدق تدرّجًا، أبطأ من Bayer)."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float64)
    pal = np.asarray(palette, dtype=np.float64)
    h, w, _ = arr.shape
    out = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        for x in range(w):
            old = arr[y, x]
            d = ((pal - old) ** 2).sum(axis=1)
            new = pal[d.argmin()]
            out[y, x] = new
            err = old - new
            if x + 1 < w:
                arr[y, x + 1] += err * 7 / 16
            if y + 1 < h:
                if x > 0:
                    arr[y + 1, x - 1] += err * 3 / 16
                arr[y + 1, x] += err * 5 / 16
                if x + 1 < w:
                    arr[y + 1, x + 1] += err * 1 / 16
    return Image.fromarray(out, "RGB")


def quantize_palette(img, palette, dither="bayer"):
    """كمّم صورة إلى لوحة ألوان.

    ``dither``: "bayer" (افتراضي) أو "floyd" أو "none".
    """
    if dither == "bayer":
        return bayer_dither(img, palette)
    if dither == "floyd":
        return floyd_steinberg(img, palette)
    if dither == "none":
        arr = np.asarray(img.convert("RGB"), dtype=np.float64)
        return Image.fromarray(_nearest_palette(arr, palette), "RGB")
    raise ValueError(f"unknown dither mode: {dither!r}")


def pixelate(img, scale=4):
    """صغّر الصورة ثم كبّرها بـ NEAREST: بكسلات كبيرة صريحة بلا تنعيم."""
    if scale <= 1:
        return img.copy()
    small = img.resize((max(1, img.width // scale), max(1, img.height // scale)),
                       Image.BOX)
    return small.resize((img.width, img.height), Image.NEAREST)


# ---------------------------------------------------------------- جسيمات
def _spark_particles(rng, n, origin, speed=(60, 260), life=(0.15, 0.35)):
    """جسيمات شرارة: سرعة شعاعية + جاذبية + ارتداد على الأرضية."""
    px, py = origin
    parts = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(*speed)
        parts.append({
            "x": float(px), "y": float(py),
            "vx": math.cos(a) * sp, "vy": math.sin(a) * sp - 60,
            "life": float(rng.uniform(*life)),
            "age": 0.0, "size": int(rng.integers(1, 3)),
        })
    return parts


def spark_burst_frames(size=(96, 72), palette="fire", n_frames=12, fps=30,
                       seed=1, n_particles=48, origin=None, gravity=950.0):
    """إطارات انفجار شرارة: جسيمات تطير وتسقط وترتد وتتلاشى.

    يعيد قائمة صور RGB بحجم ``size``؛ الإطار الأخير فارغ (المؤثر ينتهي
    بلا شيء، كما يشترط عقد pixelfx: one-shot ينتهي فارغًا).
    """
    pal = palette_ramp(PALETTES[palette], 6) if isinstance(palette, str) else palette
    rng = np.random.default_rng(seed)
    w, h = size
    ox, oy = origin if origin is not None else (w // 2, h - 12)
    parts = _spark_particles(rng, n_particles, (ox, oy))
    floor_y = h - 2
    dt = 1.0 / fps
    frames = []
    for fi in range(n_frames):
        img = Image.new("RGB", (w, h), (12, 10, 18))
        px = img.load()
        t = fi * dt
        for p in parts:
            if t >= p["life"]:
                continue
            # تقدّم الفيزياء إلى زمن الإطار الحالي
            age = t
            x = p["x"] + p["vx"] * age
            y = p["y"] + p["vy"] * age + 0.5 * gravity * age * age
            if y > floor_y:  # ارتداد واحد مخفَّف على الأرضية
                y = floor_y - (y - floor_y) * 0.4
            if not (0 <= x < w and 0 <= y < h):
                continue
            frac = 1.0 - age / p["life"]
            # اللون يبرد مع العمر: ساطع → داكن
            idx = min(len(pal) - 1, int((1 - frac) * (len(pal) - 1)))
            col = pal[len(pal) - 1 - idx]
            s = p["size"]
            for dy in range(s):
                for dx in range(s):
                    xx, yy = int(x) + dx, int(y) + dy
                    if 0 <= xx < w and 0 <= yy < h:
                        px[xx, yy] = col
            # وهج صغير حول الجسيمات الشابة
            if frac > 0.7 and 0 < int(x) < w - 1 and 0 < int(y) < h - 1:
                px[int(x) + 1, int(y)] = pal[-1]
        frames.append(img)
    return frames


# ---------------------------------------------------------------- اهتزاز وصدمة
def screen_shake(frames, amplitude=2, seed=1, decay=True):
    """أزح كل إطار بإزاحة عشوائية حتمية (تتلاشى مع الزمن إن طلبت).

    يعيد إطارات بالحجم نفسه؛ المناطق المكشوفة تُملأ بلون الخلفية الداكن.
    """
    rng = random.Random(seed)
    out = []
    n = len(frames)
    for i, fr in enumerate(frames):
        amp = amplitude * (1 - i / n) if decay else amplitude
        dx = rng.randint(-int(amp), int(amp)) if amp >= 1 else 0
        dy = rng.randint(-int(amp), int(amp)) if amp >= 1 else 0
        bg = Image.new("RGB", fr.size, (12, 10, 18))
        bg.paste(fr, (dx, dy))
        out.append(bg)
    return out


def impact_frame(img, flash=0.6, border=2, border_color=(255, 255, 255)):
    """إطار صدمة: وميض أبيض يغطي الصورة جزئيًا + حدّ ساطع حولها.

    ``flash`` بين 0 و1: نسبة المزج نحو الأبيض.
    """
    arr = np.asarray(img.convert("RGB"), dtype=np.float64)
    arr = arr * (1 - flash) + 255.0 * flash
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    if border > 0:
        px = out.load()
        w, h = out.size
        for y in range(h):
            for x in range(w):
                if x < border or x >= w - border or y < border or y >= h - border:
                    px[x, y] = border_color
    return out


def render_hit_effect(size=(96, 72), palette="fire", n_frames=12, seed=1,
                      shake_amp=2, flash_at=1, flash=0.5):
    """مؤثر ضربة كامل: شحنة (إطار ساطع) → وميض الصدمة → انتشار → تلاشٍ.

    يطبّق فكرة الـ act في pixelfx: إطار الصدمة هو لحظة التلامس، يليه
    اهتزاز يتلاشى. يعيد قائمة إطارات RGB.
    """
    frames = spark_burst_frames(size=size, palette=palette,
                                n_frames=n_frames, seed=seed)
    frames = screen_shake(frames, amplitude=shake_amp, seed=seed)
    if 0 <= flash_at < len(frames):
        frames[flash_at] = impact_frame(frames[flash_at], flash=flash)
    return frames


# ---------------------------------------------------------------- ديمو
if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "pixel_fx_out")
    os.makedirs(out_dir, exist_ok=True)

    # 1) تكميم + dithering على تدرّج اختباري
    grad = np.zeros((64, 128, 3), dtype=np.uint8)
    for x in range(128):
        grad[:, x] = (x * 2, 40 + x, 200 - x)
    base = Image.fromarray(grad, "RGB")
    q = quantize_palette(base, PALETTES["fire"], dither="bayer")
    q.save(os.path.join(out_dir, "quantized_fire.png"))
    print("quantized_fire.png colors:",
          len(q.getcolors(maxcolors=1000000) or []), "(palette size 6)")

    # 2) مؤثر ضربة كامل + GIF
    frames = render_hit_effect(size=(96, 72), palette="fire", n_frames=12,
                               seed=7, shake_amp=2, flash_at=1)
    big = [f.resize((384, 288), Image.NEAREST) for f in frames]
    big[0].save(os.path.join(out_dir, "hit_effect.gif"), save_all=True,
                append_images=big[1:], duration=33, loop=0)
    for i, f in enumerate(frames):
        f.save(os.path.join(out_dir, f"hit_frame_{i:02d}.png"))
    print("hit_effect.gif frames:", len(frames),
          "| last frame empty:", not any(
              p != (12, 10, 18) for p in frames[-1].getdata()))
    print("OK pixel_fx demo ->", out_dir)
