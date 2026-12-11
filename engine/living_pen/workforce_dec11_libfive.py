"""Fixed native libfive implicit contours to Living Pen ink; Linux x86_64."""
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

NAMES = ("libfive",)
REVISION = "918387a9220dbac2f7ab32fb35e274c6794439cf"
LIB_SHA256 = "274983386c9cbfca5056db590b0649454eb01d703e470f7b7133084b22567375"
HEADER_SHA256 = "1ce101261745a75d4cfb0253911dbe54d59f6b9a1d89e0927af33985a45431fd"
SOURCE = Path(__file__).resolve().parents[2] / "examples/workforce/libfive/motif.c"
_LIMIT = 300_000


def _pinned_bytes(path, expected, max_bytes):
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError("install the approved libfive profile locally")
    with path.open("rb") as f:
        raw = f.read(max_bytes + 1)
    if not raw or len(raw) > max_bytes or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("libfive profile bytes do not match the reviewed build")
    return raw


def validate(raw):
    """Check native contour vertices against equations independent of libfive."""
    if not 0 < len(raw) <= _LIMIT:
        raise ValueError("invalid libfive contour payload length")
    observed = json.loads(raw)
    if not isinstance(observed, list) or len(observed) != 8:
        raise ValueError("expected eight libfive contours")
    expected = [(0.0, 0.0, 1.0), (0.0, 0.0, 0.54)]
    expected.extend((1.59 * math.cos(math.pi*i/3), 1.59 * math.sin(math.pi*i/3), 0.29)
                    for i in range(6))
    remaining = set(range(8))
    paths, errors = {}, []
    for path in observed:
        if not isinstance(path, list) or not 12 <= len(path) <= 2048:
            raise ValueError("invalid libfive contour point count")
        if any(not isinstance(p, list) or len(p) != 2 or
               any(type(v) not in (float, int) or not -2 < v < 2 for v in p) for p in path):
            raise ValueError("nonfinite or out-of-bounds libfive point")
        if math.dist(path[0], path[-1]) > 1e-5 or any(a == b for a, b in zip(path, path[1:])):
            raise ValueError("libfive contour is open or degenerate")

        def error(i):
            cx, cy, radius = expected[i]
            return max(abs(math.hypot(x-cx, y-cy) - radius) for x, y in path)

        i = min(sorted(remaining), key=error)
        err = error(i)
        if err > 0.008:
            raise ValueError("native contour disagrees with independent circle equation")
        remaining.remove(i)
        errors.append(err)
        cx, cy, radius = expected[i]
        for sector in range(8):
            angle = math.pi * sector / 4
            target = (cx + radius*math.cos(angle), cy + radius*math.sin(angle))
            if min(math.dist(target, point) for point in path) > 0.027:
                raise ValueError("expected native contour sector absent")

        # Keep native positions. Make contour winding/start consistent without
        # substituting interpolated geometry for the original samples.
        points = path[:-1]
        area = sum(a[0]*b[1] - a[1]*b[0]
                   for a,b in zip(points, points[1:]+points[:1]))
        if abs(area) < 0.1:
            raise ValueError("libfive contour area is degenerate")
        if area < 0:
            points.reverse()
        start = min(range(len(points)), key=points.__getitem__)
        points = points[start:] + points[:start]
        paths[i] = [[(128+56*x)/255, (128-56*y)/255] for x,y in points+points[:1]]
    return [paths[i] for i in range(8)], max(errors)


def geometry(name, root, profiles):
    """Compile only the bundled probe against one audited host-library build."""
    if name not in NAMES:
        raise ValueError("unknown libfive probe")
    compiler = Path("/usr/bin/cc")
    if (not sys.platform.startswith("linux") or
        platform.machine() not in ("x86_64", "AMD64") or not compiler.is_file()
        or profiles is None):
        raise FileNotFoundError("trusted Linux x86_64 libfive profile and host cc required")
    profile = Path(profiles).resolve() / "dec11-libfive"
    if profile.is_symlink():
        raise ValueError("libfive profile must not be a symlink")
    header = _pinned_bytes(profile / "libfive.h", HEADER_SHA256, 128_000)
    library = _pinned_bytes(profile / "libfive.so", LIB_SHA256, 64 * 1024 * 1024)
    env = dict(PATH="/usr/bin:/bin", LANG="C", LC_ALL="C")
    fixture = SOURCE.read_bytes()
    with tempfile.TemporaryDirectory(prefix="libfive-probe-", dir=root) as d:
        w = Path(d).resolve()
        src, executable = w / "motif.c", w / "motif"
        lib = w / "libfive.so"
        (w / "libfive.h").write_bytes(header)
        lib.write_bytes(library)
        src.write_bytes(fixture)
        common = dict(cwd=w, env=env, stdin=subprocess.DEVNULL, capture_output=True)
        version = subprocess.run([str(compiler), "-dumpfullversion"], timeout=5,
                                 check=True, **common).stdout.decode("ascii").strip()
        build = subprocess.run([str(compiler), "-std=c11", "-O2", "-Wall", "-Wextra",
                                "-Werror", "-I", str(w), str(src), str(lib),
                                "-Wl,-rpath,$ORIGIN", "-lm", "-o", str(executable)], timeout=25, **common)
        if build.returncode:
            raise ValueError("host cc could not link the reviewed libfive profile")
        result = subprocess.run([str(executable)], timeout=30, **common)
        if result.returncode:
            raise ValueError("fixed native libfive contour probe failed")
        strokes, radial_error = validate(result.stdout)
    return strokes, dict(executed=name, version=REVISION[:12], revision=REVISION,
                         backend="native-libfive-c-implicit-slice", native=True,
                         fallback=False, compiler_version=version,
                         library_sha256=LIB_SHA256, header_sha256=HEADER_SHA256,
                         fixture_sha256=hashlib.sha256(fixture).hexdigest(),
                         contours=len(strokes), vertices=sum(map(len, strokes)),
                         max_radial_error_world=radial_error,
                         geometry_sha256=hashlib.sha256(result.stdout).hexdigest())
