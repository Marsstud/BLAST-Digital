"""Cinematic grade + skin retouch for the matted person. grade(rgb uint8, alpha float[0..1]) -> float32 rgb"""
import numpy as np, cv2

def _curve(x):  # gentle filmic S-curve on 0..1, slightly lifted blacks
    s = x * x * (3 - 2 * x)
    return np.clip((x * 0.7 + s * 0.3) * 0.97 + 0.02, 0, 1)

LUT = (_curve(np.linspace(0, 1, 256)) * 255).astype(np.uint8)

def grade(rgb, a):
    img = rgb.copy()
    ycc = cv2.cvtColor(img, cv2.COLOR_RGB2YCrCb)
    cr, cb = ycc[..., 1].astype(np.float32), ycc[..., 2].astype(np.float32)
    skin = ((cr > 135) & (cr < 180) & (cb > 85) & (cb < 135)).astype(np.float32) * (a > 0.5)
    skin = cv2.GaussianBlur(skin, (0, 0), 6)
    # 1) skin smoothing: edge-preserving blur, keep some texture
    sm = cv2.bilateralFilter(img, 9, 28, 7)
    detail = img.astype(np.float32) - cv2.GaussianBlur(img, (0, 0), 1.2).astype(np.float32)
    sm = sm.astype(np.float32) + 0.45 * detail
    f = img.astype(np.float32)
    f = f * (1 - 0.6 * skin[..., None]) + sm * (0.6 * skin[..., None])
    # 2) redness down, even tone (Lab a* toward neutral-warm), slight lift
    lab = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    A, B, L = lab[..., 1], lab[..., 2], lab[..., 0]
    tgtA = 147.0
    lab[..., 1] = A - skin * 0.45 * np.maximum(A - tgtA, 0)
    lab[..., 2] = B + skin * 3.5
    lab[..., 0] = L + skin * 3
    f = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    # 3) filmic contrast + teal shadows / warm highlights, slight desat
    f = cv2.LUT(f, LUT).astype(np.float32)
    lum = (0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2])[..., None] / 255
    f = f * 1.04 - lum * 255 * 0.04  # tiny saturation boost
    sh = (1 - lum) ** 2
    f += sh * np.array([-4, 1, 6], np.float32) + (lum ** 2) * np.array([6, 3, -4], np.float32)
    # 4) warm rim light from the orange backdrop
    er = cv2.erode(a, np.ones((9, 9), np.uint8))
    rim = cv2.GaussianBlur(np.clip(a - er, 0, 1), (0, 0), 6) * 1.4
    rim[: int(a.shape[0] * 0.25)] *= 0  # nothing above head
    f += rim[..., None] * np.array([90, 40, 10], np.float32)
    # 5) subtle clarity/sharpness for a crisp 'camera' look
    bl = cv2.GaussianBlur(f, (0, 0), 2.0)
    f = f + 0.35 * (f - bl) * (1 - 0.6 * skin[..., None])
    return np.clip(f, 0, 255)
