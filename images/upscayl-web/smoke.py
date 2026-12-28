"""End-to-end check against a running server: python3 smoke.py http://127.0.0.1:8080"""
import io
import json
import sys
import time
import urllib.error
import urllib.request

from PIL import Image

BASE = sys.argv[1].rstrip("/")
EXPECTED = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}


def call(path, data=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, data=data), timeout=60) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def wait_ready():
    for _ in range(60):
        try:
            if call("/healthz")[0] == 200:
                return
        except OSError:
            pass
        time.sleep(1)
    raise SystemExit("server did not start")


def picture(kind, mode="RGB"):
    image = Image.linear_gradient("L").resize((64, 48)).convert(mode)
    out = io.BytesIO()
    image.save(out, kind)
    return out.getvalue()


wait_ready()
assert b"<title>Upscayl</title>" in call("/")[1]
models = [m["id"] for m in json.loads(call("/api/models")[1])]
assert len(models) == 4, models
cases = [(m, 4, "png", picture("PNG")) for m in models]
cases += [(models[1], 2, "jpg", picture("JPEG")), (models[1], 3, "webp", picture("PNG", "RGBA"))]
for model, scale, kind, data in cases:
    status, body = call(f"/api/jobs?model={model}&scale={scale}&format={kind}", data)
    assert status == 202, body
    job_id = json.loads(body)["id"]
    for _ in range(240):
        job = json.loads(call(f"/api/jobs/{job_id}")[1])
        if job["state"] in ("done", "failed"):
            break
        time.sleep(0.5)
    assert job["state"] == "done", job
    with urllib.request.urlopen(f"{BASE}/api/jobs/{job_id}/result", timeout=60) as response:
        content_type, body = response.headers["Content-Type"], response.read()
    result = Image.open(io.BytesIO(body))
    assert content_type == Image.MIME[result.format] == EXPECTED[kind], (content_type, result.format)
    result.load()
    assert result.size == (64 * scale, 48 * scale), result.size
    assert result.convert("L").getextrema()[1] > 128, "blank result"
    print("ok", model, f"{scale}x", kind, result.size, f"{job['seconds']}s", flush=True)

good = picture("PNG")
assert call("/api/jobs", b"not an image")[0] == 400
assert call("/api/jobs?model=../../etc/passwd", good)[0] == 400
assert call("/api/jobs?scale=16", good)[0] == 400
assert call("/api/jobs?format=exe", good)[0] == 400
huge = io.BytesIO()
Image.new("L", (6000, 6000)).save(huge, "PNG")
assert call("/api/jobs?scale=4", huge.getvalue())[0] == 400
assert call("/api/jobs/" + "0" * 32)[0] == 404
assert call("/../server.py")[0] == 404
print("all checks passed")
