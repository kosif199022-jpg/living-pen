"""Pinned Punctual WebGL output consumed as measured Living Pen contours."""
import base64
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

NAMES = ("Punctual",)
REVISION = "67f846599108ef5179067ad4bf9e1c084bddd8b6"
PUNCTUAL_SHA = "9c66299d748f0b84fd76cb2427aa09757c95e9d68d48457f60c0b930f2db8b2d"
CHROME_FILES = {
    "chrome-headless-shell": "49c03407bf58bcc8186012bb079a81d524d08ec596b112c57c5774253be94f03",
    "libEGL.so": "24b13d6fdd27bc702b9b43c253bdf4fbe5bb290e2f1d54bc607a86b49f4ee270",
    "libGLESv2.so": "5cd61c70370eaf4155b14f7502b8f899e6d88a50d35978e41c8392fa31c2cf4b",
    "libvk_swiftshader.so": "9ffc01eb653d47ce0c3dadbb8e5e2b82075601803084a16e364450312c48396f",
}
SOURCE = Path(__file__).resolve().parents[2]/"examples/workforce/punctual/motifs.punctual"
# Expected projected centers and 8-bit source colors; radius = 0.42 * 128 / 2.
CIRCLES = ((74, 104.5, (230, 76, 26)), (181.5, 104.5, (38, 204, 191)),
           (127.5, 176.5, (209, 163, 41)))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_file(path, expected, limit):
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError(f"missing pinned Punctual profile component: {path.name}")
    if not 0 < path.stat().st_size <= limit:
        raise ValueError("invalid Punctual profile component size")
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
        digest = h.hexdigest()
    if digest != expected:
        raise ValueError("Punctual profile hash mismatch")


def trace(img):
    """Trace actual marked pixels; expected geometry is an oracle, not a fallback."""
    if img.size != (256,256):
        raise ValueError("Punctual canvas dimensions failed verification")
    image = img.convert("RGB")
    pixels = image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()
    strokes, stats = [], []
    for cx, cy, rgb in CIRCLES:
        mask = {divmod(i, 256)[::-1] for i, candidate in enumerate(pixels)
                if max(abs(a-b) for a,b in zip(rgb, candidate)) <= 4}
        if not 1950 <= len(mask) <= 2550:
            raise ValueError("Punctual color area failed verification")
        peak = max(math.hypot(x-cx, y-cy) for x,y in mask)
        if peak > 29.2:
            raise ValueError("unexpected Punctual contour pixels outside the expected circle")
        path = []
        for i in range(64):
            theta = 2*math.pi*i/64
            x, y = math.cos(theta), math.sin(theta)
            probes = [(round(cx+x*r/4), round(cy+y*r/4)) for r in range(124,-1,-1)]
            point = next((p for p in probes if p in mask), None)
            if point is None or not 24.8 <= math.dist((cx,cy),point) <= 28.5:
                raise ValueError("Punctual contour disagrees with projected radius")
            path.append([point[0]/255,point[1]/255])
        if len({tuple(p) for p in path}) != 64:
            raise ValueError("Punctual contour collapsed")
        strokes.append(path+[path[0]])
        stats.append({"color":rgb,"pixels":len(mask),"radius_max_px":round(peak,4)})
    return strokes, stats


def geometry(name, root, profiles):
    if (name not in NAMES or not sys.platform.startswith("linux")
        or platform.machine() not in ("x86_64", "AMD64") or profiles is None):
        raise FileNotFoundError("Punctual requires its approved Linux x86_64 profile")
    from PIL import Image
    directory = Path(profiles).resolve()/"dec12-punctual"
    if directory.is_symlink() or (directory/"chrome").is_symlink():
        raise ValueError("Punctual profile directories must not be symlinks")
    module = directory/"punctual.js"
    check_file(module, PUNCTUAL_SHA, 1_048_576)
    for filename, expected in CHROME_FILES.items():
        check_file(directory/"chrome"/filename, expected, 220_000_000)
    binary = directory/"chrome"/"chrome-headless-shell"
    vendor, fixture = module.read_bytes(), SOURCE.read_bytes()
    if sha(vendor) != PUNCTUAL_SHA or b"</script" in vendor.lower():
        raise ValueError("invalid pinned Punctual JavaScript")
    script = vendor + (
        "\nconst probe = new Sv(); probe.startAnimation(); "
        "probe.define({zone:0,text:" + json.dumps(fixture.decode("ascii")) +
        ",time:Date.now()/1000});"
    ).encode("ascii")
    integrity = base64.b64encode(hashlib.sha256(script).digest()).decode("ascii")
    html = (
        '<!doctype html><meta charset=utf-8><meta http-equiv=Content-Security-Policy '
        'content="default-src \'none\'; script-src \'sha256-' + integrity +
        '\'; style-src \'unsafe-inline\'"><style>html,body{margin:0;background:#000}'
        'canvas{width:256px!important;height:256px!important}</style><script type=module>'
    ).encode("ascii") + script + b"</script>"
    with tempfile.TemporaryDirectory(prefix="punctual-proof-", dir=root) as work:
        w = Path(work).resolve()
        page, picture = w/"probe.html", w/"native.png"
        page.write_bytes(html)
        cmd = [str(binary), "--disable-background-networking", "--enable-webgl",
               "--use-gl=angle", "--use-angle=swiftshader", "--virtual-time-budget=2800",
               "--window-size=256,256", f"--user-data-dir={w/'profile'}",
               f"--screenshot={picture}", page.as_uri()]
        result = subprocess.run(cmd, cwd=w, stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=25, env={"PATH":"/usr/bin:/bin","LANG":"C","HOME":str(w),
                                                 "XDG_CACHE_HOME":str(w/"cache")})
        if result.returncode or b"punctual 0.5.2 initialization complete" not in result.stderr:
            raise ValueError("pinned Punctual runtime did not initialize")
        if not picture.is_file() or picture.stat().st_size > 524_288:
            raise ValueError("Punctual runtime did not produce its native PNG")
        with Image.open(picture) as img:
            strokes, stats = trace(img)
        native_sha = sha(picture.read_bytes())
    return strokes, dict(executed=name, version="0.5.2", revision=REVISION,
                         backend="punctual-webgl2-swiftshader", native=True, fallback=False,
                         javascript_sha256=PUNCTUAL_SHA, fixture_sha256=sha(fixture),
                         native_png_sha256=native_sha, contours=len(strokes),
                         contour_samples=sum(map(len,strokes)), measured_colors=stats)
