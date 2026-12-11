"""Run an opt-in, fixed PhysX WASM artistic trajectory probe."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

from .language_workers import _environment

NAMES = ("PhysX",)
SOURCE = "https://github.com/fabmax/physx-js-webidl"
PINNED = {
    "physx-js-webidl.mjs": (
        4848848, "ac2baef9bbd359163c69a343238345e74968cab291419ee173103932c5374a55"
    ),
    "physx-js-webidl.wasm": (
        5407752, "f3f658feb6ebd2bccb32c155509f0178abd946538912b07cfa165f9ca4472108"
    ),
}
SCRIPT = Path(__file__).resolve().parents[2] / "examples/workforce/physx/probe.mjs"


def validate(raw):
    if not 0 < len(raw) <= 10000:
        raise ValueError("Invalid PhysX output length")
    result = json.loads(raw)
    if not isinstance(result, dict) or result.get("version") != "5.12.0":
        raise ValueError("Unexpected PhysX WASM engine version")
    rows = result.get("points")
    if not isinstance(rows, list) or len(rows) != 145:
        raise ValueError("Expected 145 PhysX samples")
    for i, row in enumerate(rows):
        if not isinstance(row, list) or len(row) != 2 or any(
            type(v) not in (int, float) or not -8 <= v <= 8 or not math.isfinite(v) for v in row
        ):
            raise ValueError("Invalid PhysX coordinate")
        x, y = row
        if abs(x - (-3 + 2*i/60)) > .001 or not .28 <= y <= 3.51:
            raise ValueError("PhysX horizontal or contact bounds mismatch")
        if i < 48 and abs(y - (3.5 - 9.81*i*(i+1)/(2*60**2))) > .001:
            raise ValueError("PhysX pre-impact gravity mismatch")
    h = [y for x, y in rows]
    contacts = [i for i in range(1, 144) if h[i] < h[i-1] and h[i] < h[i+1] and h[i] < .37]
    if len(contacts) != 2 or contacts[0] != 48 or not 125 <= contacts[1] <= 135:
        raise ValueError("Expected two measured PhysX contacts")
    peak = max(h[contacts[0]:contacts[1]])
    if not 2.3 < peak < 2.5 or h[contacts[1]+1] <= h[contacts[1]]:
        raise ValueError("PhysX restitution mismatch")
    return [[round(.08 + (x+3)/4.8*.84, 9), round(.90 - y*.23, 9)] for x, y in rows], contacts


def geometry(name, root, extension_profiles):
    if name not in NAMES:
        raise ValueError("Unknown PhysX probe")
    if extension_profiles is None:
        raise FileNotFoundError("PhysX needs an optional pinned dec11-physx profile")
    node = shutil.which("node")
    if node is None:
        raise FileNotFoundError("Node.js is required for PhysX WASM")
    working = Path(root) / "physx"
    working.mkdir()
    staged = working / "vendor"
    staged.mkdir()
    profile = Path(extension_profiles).resolve() / "dec11-physx"
    if profile.is_symlink():
        raise ValueError("PhysX profile must not be a symlink")
    for filename, (size, digest) in PINNED.items():
        source = profile / filename
        if source.is_symlink() or not source.is_file():
            raise FileNotFoundError("Expected regular pinned PhysX asset: " + filename)
        with source.open("rb") as handle:
            data = handle.read(size+1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("PhysX asset SHA-256 mismatch: " + filename)
        (staged / filename).write_bytes(data)
    script = working / "probe.mjs"
    script.write_bytes(SCRIPT.read_bytes())
    result = subprocess.run(
        [node, "--disable-warning=ExperimentalWarning", "--experimental-vm-modules", str(script)],
        cwd=working, env=_environment(), check=True, capture_output=True, timeout=10,
    )
    if result.stderr:
        raise ValueError("PhysX probe emitted diagnostics")
    points, contacts = validate(result.stdout)
    return [points], dict(
        executed=name, version="PhysX 5.12.0 via physx-js-webidl 2.9.1",
        backend="Original PhysX engine compiled to WASM; Node host, not a native OS build",
        native=True, fallback=False, points=len(points), contacts=contacts, samples_per_second=60,
        source_url=SOURCE, stdout_sha256=hashlib.sha256(result.stdout).hexdigest(),
        wasm_sha256=PINNED["physx-js-webidl.wasm"][1],
    )
