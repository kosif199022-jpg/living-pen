"""Fixed Pencil Code turtle runtime → verified Living Pen raster geometry."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
from .language_workers import _environment

NAMES = ("Pencil Code",)
ORIGIN = "https://pencilcode.net/turtlebits.js"
CHROME_SHA = "3b8ba7e7ed7d10820b3c721047ed31c285b7d62f239bd074665bf501903464e6"
BUNDLE_SHA = "3f76539f4dcfbbd4c124e4e23172ccac6732728a8b1ed9954228ac2c7e13f409"
SCRIPT = """speed Infinity
pen 'red', 3
out = [getxy()]
for i in [0...36]
  fd 3 + i * 0.5
  rt 31
  out.push getxy()
window.penProof = out
"""
RUN = r"""
const fs=require('node:fs'), path=require('node:path');
const [profile,source]=process.argv.slice(1);
const p=require(path.join(profile,'playwright-core'));
if(require(path.join(profile,'playwright-core','package.json')).version!=='1.49.1')throw Error('unexpected browser profile');
(async()=>{
 const b=await p.chromium.launch({executablePath:path.join(profile,'chromium'),
   args:['--disable-background-networking','--disable-gpu'],timeout:12000});
 try{
  const page=await b.newPage({serviceWorkers:'block',viewport:{width:256,height:256}});
  const errors=[]; page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>{
   const u=new URL(r.request().url());
   if(u.origin!=='https://probe.invalid'||u.search)return r.abort();
   if(u.pathname==='/')return r.fulfill({contentType:'text/html',body:'<!doctype html><meta charset="utf-8"><body><script src="/turtlebits.js"></script></body>'});
   if(u.pathname==='/turtlebits.js')return r.fulfill({contentType:'text/javascript',body:fs.readFileSync(path.join(profile,'turtlebits.js'))});
   return r.abort();
  });
  await page.goto('https://probe.invalid/',{timeout:12000});
  const report=await page.evaluate(src=>{
    if(typeof CoffeeScript?.compile!=='function'||typeof getxy!=='function')throw Error('Pencil Code runtime missing');
    (0,eval)(CoffeeScript.compile(src,{bare:true}));
    return {points:window.penProof,coffee:CoffeeScript.VERSION};
  },source);
  process.stdout.write(JSON.stringify({...report,errors,browser:b.version()}));
 }finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
"""

def validate(report):
    if not isinstance(report,dict):raise ValueError("invalid Pencil Code report")
    points=report.get("points")
    if report.get("coffee")!="1.8.0-c" or report.get("errors")!=[] or not isinstance(points,list) or len(points)!=37 or points[0]!=[0,0]:
        raise ValueError("Pencil Code fixture did not complete")
    clean=[]
    for i,p in enumerate(points):
        if not isinstance(p,list) or len(p)!=2:raise ValueError("invalid Pencil Code point")
        x,y=p
        if type(x) not in (int,float) or type(y) not in (int,float) or not all(math.isfinite(v) for v in (x,y)):
            raise ValueError("nonfinite Pencil Code coordinates")
        if i:
            ax,ay=points[i-1]
            # Independent verification by measuring the measured segment length and direction.
            d=math.hypot(x-ax,y-ay)
            heading=math.degrees(math.atan2(x-ax,y-ay))%360
            err=(heading-(31*(i-1))%360 + 180)%360-180
            if abs(d-(3+(i-1)*.5))>1e-4 or abs(err)>0.001:
                raise ValueError("Pencil Code segment differs from its geometric oracle")
        clean.append([round(.5+x/100,8),round(.5-y/100,8)])
    if any(not 0.07<=v<=.93 for p in clean for v in p):
        raise ValueError("Pencil Code geometry is outside the fixed frame")
    return clean

def geometry(name,root,profiles):
    if name not in NAMES:raise ValueError("unknown Pencil Code probe")
    if profiles is None:raise FileNotFoundError("prepare isolated dec8-pencilcode profile")
    profile=(Path(profiles)/"dec8-pencilcode").resolve()
    bundle=profile/"turtlebits.js"
    if not bundle.is_file() or not (profile/"chromium").is_file() or not (profile/"playwright-core").is_dir():
        raise FileNotFoundError("incomplete Pencil Code/Python-independent browser profile")
    if bundle.stat().st_size!=600131 or hashlib.sha256(bundle.read_bytes()).hexdigest()!=BUNDLE_SHA:
        raise ValueError("Pencil Code bundle SHA-256 mismatch")
    bin=profile/"chromium"
    if not 0<bin.stat().st_size<=350_000_000:raise ValueError("Pencil Code Chromium size outside limit")
    with bin.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=CHROME_SHA:raise ValueError("Pencil Code Chromium SHA-256 mismatch")
    node=shutil.which("node")
    if not node:raise FileNotFoundError("Node.js required to start the offline browser")
    r=subprocess.run([node,"-e",RUN,str(profile),SCRIPT],cwd=root,env=_environment(),capture_output=True,timeout=32)
    if r.returncode or not 0<len(r.stdout)<12000:raise ValueError("offline Pencil Code run failed: "+r.stderr.decode(errors="replace")[-300:])
    report=json.loads(r.stdout)
    points=validate(report)
    if not isinstance(report.get("browser"),str) or not report["browser"].startswith("131."):
        raise ValueError("unexpected Pencil Code Chromium version")
    return [points],{"executed":name,"version":f"Pencil Code turtlebits / CoffeeScript {report['coffee']}",
      "browser":report["browser"],"source_url":ORIGIN,"bundle_sha256":BUNDLE_SHA,"points":len(points),
      "backend":"original Pencil Code CoffeeScript + jQuery Turtle in offline Chromium","native":True,"fallback":False,
      "geometry_sha256":hashlib.sha256(json.dumps(points,separators=(",",":")).encode()).hexdigest()}
