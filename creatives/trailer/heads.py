"""Cut the actor's head out of the talking-head take, one RGBA PNG per frame.
python3 heads.py <src.mov> <alpha.mkv> <out_dir>
Face found with OpenCV Haar cascade, box smoothed over time, head normalised to a fixed size
(face width = FW px) so it can be stuck on a paper-cutout body.
"""
import sys, os, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ugc'))
from grade import grade

src, alpha, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
W, H = 1080, 1920
OW, OH, FW = 640, 760, 300          # output canvas and face width inside it
FACE_CX, FACE_TOP = OW / 2, 250      # where the face box goes in the canvas

def frames(path, fmt, ch):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", fmt, "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * ch)
        if len(b) < W * H * ch: break
        yield np.frombuffer(b, np.uint8).reshape((H, W, ch) if ch > 1 else (H, W))

casc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
data = list(zip(frames(src, 'rgb24', 3), frames(alpha, 'gray', 1)))
boxes = []
last = None
for rgb, a in data:
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    small = cv2.resize(g, (W // 2, H // 2))
    f = casc.detectMultiScale(small, 1.1, 6, minSize=(120, 120))
    if len(f):
        x, y, w, h = max(f, key=lambda r: r[2] * r[3]) * 2
        last = np.float32([x + w / 2, y, w])
    boxes.append(last)
# fill gaps, then smooth (centred moving average) so the head does not jitter
first = next(b for b in boxes if b is not None)
boxes = [first if b is None else b for b in boxes]
for i in range(1, len(boxes)):
    if boxes[i] is None: boxes[i] = boxes[i - 1]
B = np.array(boxes)
k = 9
Bs = np.array([B[max(0, i - k):i + k + 1].mean(0) for i in range(len(B))])
np.save(os.path.join(out, 'boxes.npy'), Bs)

for i, (rgb, a) in enumerate(data):
    cx, top, fw = Bs[i]
    s = FW / fw
    M = np.float32([[s, 0, FACE_CX - cx * s], [0, s, FACE_TOP - top * s]])
    af = np.clip((a.astype(np.float32) / 255 - 0.08) / 0.92, 0, 1)
    g = grade(rgb, af).astype(np.uint8)
    hr = cv2.warpAffine(g, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    ha = cv2.warpAffine(af, M, (OW, OH), flags=cv2.INTER_LINEAR, borderValue=0)
    # neck cut: soft edge a little under the chin (face box bottom = FACE_TOP + FW)
    yy = np.arange(OH, dtype=np.float32)[:, None]
    cut = np.clip((FACE_TOP + FW * 1.22 - yy) / 18, 0, 1)
    ha = ha * cut
    rgba = np.dstack([hr, (ha * 255).astype(np.uint8)])
    cv2.imwrite(os.path.join(out, f'h_{i:04d}.png'), cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
print('heads', len(data))
