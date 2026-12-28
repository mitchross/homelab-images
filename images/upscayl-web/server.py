"""Small web server around the Upscayl engine: one upscale at a time, results kept for 30 minutes."""
import io
import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from PIL import Image, ImageOps

ENGINE = os.environ.get("UPSCAYL_BIN", "/opt/upscayl/upscayl-bin")
MODELS_DIR = os.environ.get("UPSCAYL_MODELS", "/opt/upscayl/models")
PORT = int(os.environ.get("PORT", "8080"))
JOB_TIMEOUT = int(os.environ.get("UPSCAYL_JOB_TIMEOUT", "1800"))
INDEX = Path(__file__).with_name("index.html")
MAX_BYTES = 50 * 1024 * 1024
MAX_OUTPUT_PIXELS = 100_000_000
KEEP_SECONDS = 1800
MODELS = {
    "upscayl-standard-4x": "Standard",
    "upscayl-lite-4x": "Lite (fastest)",
    "hfa2k-4x": "High fidelity",
    "digital-art-4x": "Digital art",
}
SCALES = {2, 3, 4}
TYPES = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}
PROGRESS = re.compile(rb"(\d+(?:\.\d+)?)%")

Image.MAX_IMAGE_PIXELS = MAX_OUTPUT_PIXELS
WORK = Path(tempfile.gettempdir()) / "upscayl-web"
jobs = {}
jobs_lock = threading.Lock()
pending = queue.Queue(maxsize=4)
# Decoding a large upload takes a lot of memory, so only one runs at a time.
preparing = threading.BoundedSemaphore(1)
worker_thread = None


class BadRequest(Exception):
    pass


def prepare(data, scale, path):
    """Check the upload is a real image of a sane size, then store it as PNG."""
    try:
        image = Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"])
        if image.width * image.height * scale * scale > MAX_OUTPUT_PIXELS:
            raise BadRequest("The result would be over 100 megapixels. Pick a smaller image or scale.")
        image = ImageOps.exif_transpose(image)
        alpha = "A" in image.getbands() or "transparency" in image.info
        image.convert("RGBA" if alpha else "RGB").save(path, "PNG", compress_level=1)
    except BadRequest:
        raise
    except Exception as exc:
        raise BadRequest("That file is not a readable PNG, JPEG or WebP image.") from exc


def run(job):
    command = [ENGINE, "-i", str(job["input"]), "-o", str(job["output"]), "-m", MODELS_DIR,
               "-n", job["model"], "-s", str(job["scale"]), "-f", job["format"]]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    timer = threading.Timer(JOB_TIMEOUT, process.kill)
    timer.start()
    log = b""
    try:
        while chunk := process.stdout.read1(4096):
            log = (log + chunk)[-8192:]
            found = PROGRESS.findall(chunk)
            if found:
                job["progress"] = min(100.0, float(found[-1]))
        code = process.wait()
    finally:
        timer.cancel()
    # The engine can exit 0 without writing a file, so check the result itself.
    if code != 0 or not job["output"].is_file() or not job["output"].stat().st_size:
        print(f"job {job['id']} failed, exit {code}:\n{log.decode(errors='replace')}", flush=True)
        raise RuntimeError("The upscaler failed. The pod log has the details.")


def worker():
    while True:
        job = pending.get()
        started = time.time()
        job["state"] = "running"
        try:
            run(job)
            job["state"] = "done"
        except Exception as exc:
            job["error"] = str(exc)
            job["state"] = "failed"
        job["seconds"] = round(time.time() - started, 1)
        job["finished"] = time.time()
        try:
            job["input"].unlink(missing_ok=True)
        except OSError as exc:
            print(f"job {job['id']} cleanup failed: {exc}", flush=True)
        print(f"job {job['id']} {job['state']} {job['model']} x{job['scale']} {job['seconds']}s", flush=True)


def cleaner():
    while True:
        time.sleep(60)
        with jobs_lock:
            old = [j for j in jobs.values() if j["finished"] and time.time() - j["finished"] > KEEP_SECONDS]
            for job in old:
                del jobs[job["id"]]
        for job in old:
            shutil.rmtree(job["dir"], ignore_errors=True)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 120

    def log_message(self, *args):
        pass

    def reply(self, status, body, content_type="application/json", headers=()):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            return self.reply(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        if path == "/healthz":
            alive = worker_thread is not None and worker_thread.is_alive()
            return self.reply(200 if alive else 503, {"ok": alive})
        if path == "/api/models":
            return self.reply(200, [{"id": k, "name": v} for k, v in MODELS.items()])
        match = re.fullmatch(r"/api/jobs/([0-9a-f]{32})(/result)?", path)
        with jobs_lock:
            job = jobs.get(match[1]) if match else None
        if not job:
            return self.reply(404, {"error": "Not found"})
        if not match[2]:
            return self.reply(200, {k: job[k] for k in ("id", "state", "progress", "error", "seconds")})
        if job["state"] != "done":
            return self.reply(409, {"error": "Not finished"})
        try:
            result = job["output"].open("rb")
        except FileNotFoundError:
            return self.reply(404, {"error": "Not found"})
        with result:
            self.send_response(200)
            self.send_header("Content-Type", TYPES[job["format"]])
            self.send_header("Content-Length", str(os.fstat(result.fileno()).st_size))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            shutil.copyfileobj(result, self.wfile, 256 * 1024)

    def do_POST(self):
        self.close_connection = True
        url = urlparse(self.path)
        if url.path != "/api/jobs":
            return self.reply(404, {"error": "Not found"}, headers=[("Connection", "close")])
        folder = None
        locked = False
        try:
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            model = query.get("model", "upscayl-standard-4x")
            scale = query.get("scale", "4")
            kind = query.get("format", "png")
            if model not in MODELS or kind not in TYPES or scale not in {str(s) for s in SCALES}:
                raise BadRequest("Unknown model, scale or format.")
            length = self.headers.get("Content-Length", "")
            if not length.isdigit() or not 0 < int(length) <= MAX_BYTES:
                raise BadRequest("Send one image of up to 50 MB.")
            locked = preparing.acquire(timeout=30)
            if not locked or pending.full():
                raise queue.Full
            data = self.rfile.read(int(length))
            folder = Path(tempfile.mkdtemp(dir=WORK))
            job = {"id": uuid.uuid4().hex, "dir": folder, "input": folder / "in.png", "output": folder / f"out.{kind}",
                   "model": model, "scale": int(scale), "format": kind, "state": "queued", "progress": 0.0,
                   "error": None, "seconds": None, "finished": None}
            prepare(data, job["scale"], job["input"])
            with jobs_lock:
                jobs[job["id"]] = job
                try:
                    pending.put_nowait(job)
                except queue.Full:
                    del jobs[job["id"]]
                    raise
            folder = None  # The queued job owns its files now.
            return self.reply(202, {"id": job["id"]}, headers=[("Connection", "close")])
        except (BadRequest, queue.Full) as exc:
            if folder:
                shutil.rmtree(folder, ignore_errors=True)
            busy = isinstance(exc, queue.Full)
            message = "Too many images are waiting. Try again soon." if busy else str(exc)
            return self.reply(429 if busy else 400, {"error": message}, headers=[("Connection", "close")])
        except OSError:
            if folder:
                shutil.rmtree(folder, ignore_errors=True)
            raise
        finally:
            if locked:
                preparing.release()


if __name__ == "__main__":
    # /tmp survives a container restart, so clear what the last process left behind.
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(mode=0o700)
    worker_thread = threading.Thread(target=worker, daemon=True)
    worker_thread.start()
    threading.Thread(target=cleaner, daemon=True).start()
    print(f"listening on {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
