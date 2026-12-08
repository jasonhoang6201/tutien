"""
Sinh animation từ một khung tĩnh bằng PixelLab (POST /v2/animate-with-text-v3), lưu từng khung PNG.

Chạy: python3 tools/art/pixellab_animate.py <khung.png> "<mô tả động tác>" <số khung> <thư mục ra> [--pad 12]

- Khung vào được nới thêm --pad pixel trong suốt mỗi bên trước khi gửi, để tay và thước có chỗ chuyển động
  (sprite xoay 8 hướng phủ gần kín khung 56×61). Khung ra giữ cỡ đã nới.
- Key đọc từ PIXELLAB_API_KEY trong .env ở gốc repo. Mỗi lần gọi tốn 1 lượt sinh.
- Job chạy nền: poll GET /v2/background-jobs/{id} mỗi 4 giây.
"""
import argparse, base64, io, json, os, sys, time, urllib.error, urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("action"); ap.add_argument("frames", type=int); ap.add_argument("out")
ap.add_argument("--pad", type=int, default=12)
ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
key = [l.split("=", 1)[1].strip().strip('"') for l in open(os.path.join(ROOT, ".env")) if l.startswith("PIXELLAB_API_KEY=")][0]


def call(method, path, body=None):
    req = urllib.request.Request("https://api.pixellab.ai/v2" + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:800]); sys.exit(1)


src = Image.open(a.src).convert("RGBA")
P = a.pad
img = Image.new("RGBA", (src.width + 2 * P, src.height + 2 * P)); img.paste(src, (P, P))
buf = io.BytesIO(); img.save(buf, "PNG")
job = call("POST", "/animate-with-text-v3", {
    "first_frame": {"type": "base64", "base64": base64.b64encode(buf.getvalue()).decode(), "format": "png"},
    "action": a.action, "frame_count": a.frames, "no_background": True, "seed": a.seed})
jid = job["background_job_id"]; print("job", jid, flush=True)
t0 = time.time()
while True:
    time.sleep(4)
    r = call("GET", "/background-jobs/" + jid)
    if r["status"] != "processing": break
print("status", r["status"], "sau", int(time.time() - t0), "giây", "usage", r.get("usage"))
lr = r.get("last_response") or {}
if r["status"] != "completed": print(json.dumps(lr)[:800]); sys.exit(1)
os.makedirs(a.out, exist_ok=True)
for i, im in enumerate(lr["images"]):
    d = (im["base64"] if isinstance(im, dict) else im).split(",", 1)[-1]
    open(os.path.join(a.out, f"{i}.png"), "wb").write(base64.b64decode(d))
print("lưu", len(lr["images"]), "khung vào", a.out)
