"""Fixed offline DXOpal 1.6.0 probe: Ruby -> native Canvas 2D -> Living Pen."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from .language_workers import _environment

NAMES = ("DXOpal",)
VERSION = "1.6.0"
GEM_URL = "https://rubygems.org/downloads/dxopal-1.6.0.gem"
GEM_SHA256 = "f6cbad56ee7a6ee202faccebdf9e2b883920efb8e6f3e6a701664a380f274dec"
JS_SHA256 = "512f9262dbd5e64843b668774611f76ac8d99224a7cea122cbb7929ae367195e"
CHROMIUM_SHA256 = "3b8ba7e7ed7d10820b3c721047ed31c285b7d62f239bd074665bf501903464e6"
SOURCE = """img = DXOpal::Image.new(224, 144, [0,0,0])
(0..16).each do |i|
  x = 12 + 12*i
  y = 48 + (3*(i-8)**2).div(4) + (i % 3)
  img.box_fill(x-1,y-1,x+2,y+2,[255,0,0])
end
img"""
RUN = r"""
const [pw,chrome,engine,source] = process.argv.slice(1);
const {chromium}=require(pw);
(async()=>{
  const browser=await chromium.launch({executablePath:chrome,timeout:12000,
    args:['--disable-background-networking','--disable-gpu']});
  try {
    const page=await browser.newPage({serviceWorkers:'block'});
    const errors=[]; page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>r.abort());
    await page.setContent('<!doctype html><meta charset=utf-8>');
    await page.addScriptTag({path:engine});
    const proof=await page.evaluate(source=>{
      const image=window.Opal.eval(source);
      const canvas=image.$canvas();
      const rgba=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
      const chunks=[];
      for(let i=0;i<rgba.length;i+=4096) chunks.push(String.fromCharCode(...rgba.slice(i,i+4096)));
      return {version:window.Opal.eval('DXOpal::VERSION'),w:canvas.width,h:canvas.height,
              rgba:btoa(chunks.join(''))};
    },source);
    process.stdout.write(JSON.stringify({...proof,errors,chromium:browser.version()}));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
"""

def _check(path, expected, maximum):
    if not path.is_file():
        raise FileNotFoundError(f"DXOpal profile is missing {path.name}")
    if not 0 < path.stat().st_size <= maximum:
        raise ValueError(f"invalid DXOpal profile size: {path.name}")
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"DXOpal profile SHA-256 mismatch: {path.name}")


def validate(raw):
    if not 0 < len(raw) < 180_000:
        raise ValueError("invalid DXOpal report length")
    report = json.loads(raw)
    if not isinstance(report, dict) or (report.get("version"), report.get("w"), report.get("h"),
                                      report.get("errors")) != (VERSION, 224, 144, []):
        raise ValueError("DXOpal build or canvas mismatch")
    raster = base64.b64decode(report.get("rgba", ""), validate=True)
    if len(raster) != 224*144*4:
        raise ValueError("invalid DXOpal canvas length")
    # Independent integer parabola in centered-free form; inspect EVERY native
    # pixel, including background, not vectors reported by the Ruby fixture.
    oracle = {(x+dx, 96 - (3*i*(16-i)+3)//4 + i%3 + dy)
              for i,x in enumerate(range(12,205,12))
              for dx in (-1,0,1) for dy in (-1,0,1)}
    marks = {i: [] for i in range(17)}
    for p in range(224*144):
        y,x = divmod(p,224)
        rgba = raster[p*4:p*4+4]
        if (x,y) in oracle:
            if rgba != b"\xff\x00\x00\xff":
                raise ValueError("DXOpal raster differs from independent ink oracle")
            marks[(x-11)//12].append((x,y))
        elif rgba != b"\x00\x00\x00\xff":
            raise ValueError("DXOpal raster differs from independent background oracle")
    points = [[round(sum(x for x,_ in mark)/9/223,8), round(sum(y for _,y in mark)/9/143,8)]
              for mark in marks.values()]
    return points, len(oracle), hashlib.sha256(raster).hexdigest(), report.get("chromium")


def geometry(name, root, profiles):
    if name not in NAMES:
        raise ValueError("unknown DXOpal worker name")
    if profiles is None:
        raise FileNotFoundError("requires isolated dec8-dxopal profile")
    base = Path(profiles).resolve() / "dec8-dxopal"
    engine = base / "dxopal.min.js"
    chrome = (base / "chromium").resolve()
    pw = base / "node_modules/playwright-core"
    _check(engine, JS_SHA256, 5_000_000)
    _check(chrome, CHROMIUM_SHA256, 350_000_000)
    manifest = json.loads((pw / "package.json").read_bytes())
    if (manifest.get("name"),manifest.get("version")) != ("playwright-core","1.49.1"):
        raise ValueError("unexpected Playwright build for DXOpal")
    node = shutil.which("node")
    if not node:
        raise FileNotFoundError("Node required for isolated Playwright")
    root = Path(root).resolve()
    env = dict(_environment(),HOME=str(root),XDG_CONFIG_HOME=str(root),XDG_CACHE_HOME=str(root))
    out = subprocess.run([node,"-e",RUN,str(pw),str(chrome),str(engine),SOURCE],cwd=root,
                         env=env,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=35)
    points, ink, digest, browser = validate(out.stdout)
    if not isinstance(browser,str) or not browser.startswith("131."):
        raise ValueError("unexpected Chromium reported by DXOpal harness")
    return [points], dict(executed=name,version=VERSION,native=True,fallback=False,
        backend="DXOpal bundled Opal Ruby interpreter and Canvas 2D", license="MIT",
        points=len(points),native_ink_pixels=ink,native_rgba_sha256=digest,
        source_url=GEM_URL,source_sha256=GEM_SHA256,engine_js_sha256=JS_SHA256,
        chromium_version=browser,chromium_sha256=CHROMIUM_SHA256,
        geometry_sha256=hashlib.sha256(json.dumps(points).encode()).hexdigest())
