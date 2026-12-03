"""Local Living Pen program and bounded, transport-only MCP stdio interface."""

import argparse
import base64
import hashlib
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
from urllib.parse import parse_qs, urlsplit
import webbrowser

from . import frame_exchange, unified_scene
from .paper_surface import PROFILES

VERSION = "1.0.0"
MAX_INPUT = 1_000_000
HERE = Path(__file__).resolve().parent
FORMATS = {
    "png": "image/png", "svg": "image/svg+xml", "json": "application/json", "mp4": "video/mp4"
}


def sample(style=""):
    fname = "sample_paper_rose.json" if style == "wash" else "sample_unified_scene.json"
    return json.loads((HERE / fname).read_text(encoding="utf-8"))


def status():
    import numpy
    from PIL import __version__ as pillow
    ffmpeg, ffprobe = bool(shutil.which("ffmpeg")), bool(shutil.which("ffprobe"))
    return dict(version=VERSION, python=sys.version.split()[0], numpy=numpy.__version__,
                pillow=pillow, ffmpeg=ffmpeg, ffprobe=ffprobe, paper_profiles=list(PROFILES),
                formats=["png","svg","json"] + (["mp4"] if ffmpeg and ffprobe else []))


def render(spec, frame, kind):
    if not isinstance(kind, str) or kind not in FORMATS:
        raise ValueError("format must be png, svg, json or mp4")
    scene = unified_scene.LivingPenScene(spec)
    unified_scene.integer(frame, 0, scene.n-1)
    if kind == "png":
        from PIL import Image
        pixels, _ = scene.render_frame(frame)
        out = BytesIO()
        Image.fromarray(pixels).save(out, format="PNG")
        return out.getvalue()
    if kind in ("svg", "json"):
        packet = frame_exchange.make_packet(scene, frame)
        fn = frame_exchange.svg_bytes if kind == "svg" else frame_exchange.json_bytes
        return fn(packet)
    if scene.n * scene.w * scene.h > 12_000_000 or scene.n > 96:
        raise ValueError("Studio video limit: 96 frames / 12 million pixel-frames; use CLI for larger scenes")
    if not all(shutil.which(x) for x in ("ffmpeg","ffprobe")):
        raise ValueError("MP4 export needs FFmpeg and ffprobe on PATH")
    with tempfile.TemporaryDirectory(prefix="living-pen-video-") as folder:
        p = Path(folder)/"scene.mp4"
        unified_scene.export(scene, p, approved=True)
        return p.read_bytes()


STATIC = {"/studio.js": ("studio.js","application/javascript; charset=utf-8"),
          "/studio.css": ("studio.css","text/css; charset=utf-8")}


class StudioHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *_):
        pass

    def path_only(self):
        return urlsplit(self.path).path

    def reply(self, code, mime, data, filename=None):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "img-src blob: 'self'; media-src blob: 'self'; base-uri 'none'; frame-ancestors 'none'")
        if filename:
            self.send_header("Content-Disposition", 'attachment; filename="' + filename + '"')
        self.end_headers()
        self.wfile.write(data)

    def json_reply(self, code, payload):
        self.reply(code, "application/json; charset=utf-8",
                   json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def permitted(self, *, api=False):
        if self.headers.get("Host") != self.server.host_header:
            self.json_reply(403, {"error":"Use the exact localhost URL shown by the launcher"})
            return False
        if api:
            origin = self.headers.get("Origin")
            token = self.headers.get("X-Living-Pen-Session", "")
            if (origin is not None and origin != self.server.origin) or not compare_digest(
                    token.encode("latin-1"), self.server.token.encode()):
                self.json_reply(403, {"error":"Invalid local session"})
                return False
        return True

    def do_GET(self):
        if not self.permitted():
            return
        path = self.path_only()
        if path == "/":
            data = (HERE/"studio_ui"/"index.html").read_bytes().replace(
                b"LOCAL_SESSION_TOKEN", self.server.token.encode())
            self.reply(200,"text/html; charset=utf-8",data)
        elif path in STATIC:
            filename,mime = STATIC[path]
            self.reply(200,mime,(HERE/"studio_ui"/filename).read_bytes())
        elif path in ("/api/sample","/api/status"):
            if self.permitted(api=True):
                if path.endswith("sample"):
                    try:
                        style = parse_qs(urlsplit(self.path).query,max_num_fields=8).get("style",[""])[0]
                    except ValueError:
                        self.json_reply(400, {"error":"Invalid sample query"})
                        return
                    self.json_reply(200,sample(style))
                else:
                    self.json_reply(200,status())
        else:
            self.json_reply(404, {"error":"Not found"})

    def do_POST(self):
        if not self.permitted(api=True):
            return
        if self.path_only() != "/api/render":
            self.json_reply(404, {"error":"Not found"})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_reply(415, {"error":"Expected application/json"})
            return
        size = self.headers.get("Content-Length","")
        if not size.isascii() or not size.isdecimal() or len(size) > 7 or not 1 <= int(size) <= MAX_INPUT:
            self.json_reply(413, {"error":"Scene JSON must be between 1 byte and 1 MB"})
            return
        if not self.server.render_lock.acquire(blocking=False):
            self.json_reply(409, {"error":"A render is already running"})
            return
        try:
            payload = json.loads(self.rfile.read(int(size)))
            if not isinstance(payload, dict) or not {"scene","format"} <= payload.keys():
                raise ValueError("scene and format required")
            kind = payload["format"]
            data = render(payload["scene"], payload.get("frame",0), kind)
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            self.json_reply(400, {"error":str(exc)[:240]})
        except (OSError, ImportError, subprocess.SubprocessError):
            self.json_reply(500, {"error":"Local render failed; check dependencies and input"})
        else:
            self.reply(200, FORMATS[kind], data, "living-pen."+kind)
        finally:
            self.server.render_lock.release()


def create_server(port=0):
    server = ThreadingHTTPServer(("127.0.0.1",port),StudioHandler)
    server.host_header = f"127.0.0.1:{server.server_port}"
    server.origin = "http://" + server.host_header
    server.token = secrets.token_hex(24)
    server.render_lock = threading.Lock()
    return server


TOOLS = [
    {"name":"living_pen_status","description":"Check the local Living Pen runtime and export availability.",
     "inputSchema":{"type":"object","properties":{},"additionalProperties":False},
     "annotations":{"readOnlyHint":True,"openWorldHint":False}},
    {"name":"living_pen_sample","description":"Get an original editable Living Pen v1 scene as JSON.",
     "inputSchema":{"type":"object","properties":{},"additionalProperties":False},
     "annotations":{"readOnlyHint":True,"openWorldHint":False}},
    {"name":"living_pen_render_frame","description":"Render a single Living Pen scene frame to PNG, SVG or geometry JSON; no filesystem reads from input.",
     "inputSchema":{"type":"object","properties":{"scene":{"type":"object"}, "frame":{"type":"integer","minimum":0},
                   "format":{"type":"string","enum":["png","svg","json"]}},
                    "required":["scene"],"additionalProperties":False},
     "annotations":{"readOnlyHint":True,"openWorldHint":False}},
]


class StdioServer:
    """Small MCP JSON-RPC server. No incoming executable code, path, URL or arbitrary system action."""
    VERSIONS = ("2025-06-18","2025-03-26","2024-11-05")

    @staticmethod
    def text(value):
        return {"content":[{"type":"text","text":json.dumps(value, ensure_ascii=False)}]}

    def dispatch(self, req):
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
            return {"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid Request"}}
        if "id" not in req:
            return None
        rid, method, p = req["id"],req["method"],req.get("params",{})
        out = {"jsonrpc":"2.0","id":rid}
        if not isinstance(p,dict):
            return dict(out,error={"code":-32602,"message":"Invalid params"})
        if method == "initialize":
            v = p.get("protocolVersion")
            result=dict(protocolVersion=v if v in self.VERSIONS else self.VERSIONS[0],
                        capabilities={"tools":{}},serverInfo={"name":"living-pen","version":VERSION})
        elif method == "ping":
            result={}
        elif method == "tools/list":
            result={"tools":TOOLS}
        elif method == "tools/call":
            try:
                tool, args = p.get("name"),p.get("arguments",{})
                if not isinstance(args,dict):
                    raise ValueError("arguments must be an object")
                if tool == "living_pen_status" and not args:
                    result=self.text(status())
                elif tool == "living_pen_sample" and not args:
                    result=self.text(sample())
                elif tool == "living_pen_render_frame" and "scene" in args and not (args.keys() - {"scene","frame","format"}):
                    fmt=args.get("format","png")
                    if fmt not in ("png","svg","json"):
                        raise ValueError("invalid MCP frame format")
                    raw=render(args["scene"],args.get("frame",0),fmt)
                    if len(raw)>1_500_000:
                        raise ValueError("Result exceeds 1.5 MB; use the Studio or CLI")
                    if fmt == "png":
                        result={"content":[{"type":"image","data":base64.b64encode(raw).decode(),"mimeType":"image/png"}]}
                    else:
                        result={"content":[{"type":"text","text":raw.decode("utf-8")}]}
                else:
                    raise ValueError("unknown tool or invalid arguments")
            except (KeyError,ValueError,TypeError,OSError,RecursionError) as exc:
                result=dict(self.text({"error":str(exc)[:240]}),isError=True)
        else:
            return dict(out,error={"code":-32601,"message":"Method not found"})
        return dict(out,result=result)

    def run(self):
        while raw := sys.stdin.buffer.readline(MAX_INPUT+1):
            if len(raw)>MAX_INPUT:
                if not raw.endswith(b"\n"):
                    break
                reply={"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Input too large"}}
            else:
                try:
                    reply=self.dispatch(json.loads(raw.decode("utf-8")))
                except (ValueError,RecursionError):
                    reply={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
            if reply is not None:
                line=json.dumps(reply,ensure_ascii=False,separators=(",",":")).encode("utf-8")
                sys.stdout.buffer.write(line+b"\n")
                sys.stdout.buffer.flush()


def main():
    p=argparse.ArgumentParser(description="Living Pen Studio and MCP")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--mcp",action="store_true")
    mode.add_argument("--doctor",action="store_true")
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--port",type=int,default=0)
    a=p.parse_args()
    if a.mcp:
        StdioServer().run()
    elif a.doctor:
        print(json.dumps(status()))
    else:
        with create_server(a.port) as server:
            print("Living Pen Studio: " + server.origin,flush=True)
            if not a.no_browser:
                webbrowser.open(server.origin)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0
