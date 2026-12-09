"""Composite talking-head UGC creative.
python3 composite.py <src.mov> <alpha.mkv> <frames_dir> <out_video.mp4> <duration> [preview_times]
bg.png + person (RGB from src, alpha from RVM matte, punch-in zooms) + overlay frames -> raw video (no audio).
"""
import sys, subprocess, numpy as np, cv2, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grade import grade

src, alpha, fdir, out, dur = sys.argv[1:6]
preview = [float(x) for x in sys.argv[6].split(',')] if len(sys.argv) > 6 else None
W, H, FPS = 1080, 1920, 30
END = float(dur)
BASE = float(os.environ.get('BASE', 0.92))   # person scale, anchored bottom-centre
FOCUS = os.environ.get('FOCUS')               # source y of the face: zoom keeps it in place
# punch-ins: (start, end, extra zoom, focus y in source px)
# comic outline: orange stroke + ink keyline + soft orange glow
ORANGE = np.float32([255, 77, 31]); INK = np.float32([17, 17, 17])
R_OR, R_INK, GLOW = 13, 6, 0.55
OUTLINE = os.environ.get('OUTLINE', '1') != '0'   # OUTLINE=0: no comic outline/glow
PUNCH = [(3.38, 3.90, 0.07, 760), (4.80, 5.46, 0.04, 760), (14.84, 15.44, 0.09, 760), (15.46, 99, 0.0, 760)]
# env PUNCH='[[start,end,zoom,hard],...]' overrides; hard=1 jumps instantly (hides jump cuts)
if os.environ.get('PUNCH'):
    import json
    PUNCH = [(a, b, k, 760, h) for a, b, k, h in json.loads(os.environ['PUNCH'])]

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def zoom_at(t):
    z = 0.0
    for a, b, k, _, *hard in PUNCH:
        if k and hard and hard[0]:
            if a <= t < b: z = max(z, k)
            continue
        if k and a - 0.12 <= t <= b + 0.25:
            z = max(z, k * ease((t - a + 0.12) / 0.12) * (1 - ease((t - b) / 0.25)))
    return z

def read_frames(path, fmt, ch):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", fmt, "-"], stdout=subprocess.PIPE)
    size = W * H * ch
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, ch) if ch > 1 else np.frombuffer(b, np.uint8).reshape(H, W)

bg = cv2.cvtColor(cv2.imread(os.path.join(fdir, "bg.png")), cv2.COLOR_BGR2RGB).astype(np.float32)
frames = list(zip(read_frames(src, "rgb24", 3), read_frames(alpha, "gray", 1)))
n_src = len(frames)
total = round(END * FPS)

enc = None
if not preview:
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)

prev_ms = None
idx = [round(t * FPS) for t in preview] if preview else range(total)
for i in idx:
    t = i / FPS
    rgb, a = frames[min(i, n_src - 1)]
    a = np.clip((a.astype(np.float32) / 255 - 0.08) / 0.92, 0, 1)
    rgb = grade(rgb, a).astype(np.uint8)
    s = BASE * (1 + zoom_at(t))
    fy = 760
    # scale about bottom-centre, but drift toward the face when zoomed
    z = s / BASE - 1
    ty = H - H * s + (fy * s - fy) * 0 - z * 260
    if FOCUS:
        yf = float(FOCUS)
        ty = (H - H * BASE + yf * BASE) - yf * s
    M = np.float32([[s, 0, W / 2 - W / 2 * s], [0, s, ty]])
    prgb = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    pa = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    # keep body attached to the bottom edge when zoomed in
    pa[int(H * 0.97):, :] = np.maximum(pa[int(H * 0.97):, :], 0)
    # smooth the matte (spatially + over time) so the outline does not crawl
    ms = cv2.GaussianBlur(pa, (0, 0), 2.5)
    ms = ms if prev_ms is None else 0.6 * ms + 0.4 * prev_ms
    prev_ms = ms
    sk = 1 + z  # stroke grows with punch-ins
    d = cv2.distanceTransform((ms < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    o_or = np.clip(R_OR * sk + 1 - d, 0, 1)                 # orange band (and inside)
    o_ink = np.clip((R_OR + R_INK) * sk + 1 - d, 0, 1)      # ink keyline
    o_ink[int(H * 0.985):, :] = 0; o_or[int(H * 0.985):, :] = 0
    if not OUTLINE:
        o_or[:] = 0; o_ink[:] = 0
    glow = cv2.GaussianBlur(o_or, (0, 0), 38)
    sh = cv2.GaussianBlur(np.roll(np.roll(o_ink if OUTLINE else ms, 16, 0), 16, 1), (0, 0), 7)
    frame = bg * (1 - 0.38 * sh[..., None])
    g = (GLOW * glow)[..., None]
    frame = frame + (ORANGE * 1.05 - frame) * g
    frame = frame * (1 - o_ink[..., None]) + INK * o_ink[..., None]
    frame = frame * (1 - o_or[..., None]) + ORANGE * o_or[..., None]
    frame = frame * (1 - pa[..., None]) + prgb * pa[..., None]
    ov = cv2.imread(os.path.join(fdir, f"ov_{i:04d}.png") if not preview else os.path.join(fdir, f"t{t:.2f}.png"), cv2.IMREAD_UNCHANGED)
    if ov is not None:
        oa = ov[..., 3:4].astype(np.float32) / 255
        orgb = cv2.cvtColor(ov[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32)
        frame = frame * (1 - oa) + orgb * oa
    frame = np.clip(frame, 0, 255).astype(np.uint8)
    if preview:
        cv2.imwrite(os.path.join(fdir, f"pv_{t:.2f}.jpg"), cv2.cvtColor(frame, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        enc.stdin.write(frame.tobytes())
if enc:
    enc.stdin.close(); enc.wait()
print("ok", len(list(idx)) if preview else total)
