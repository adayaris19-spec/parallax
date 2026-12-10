# Checks on a finished clip's frames: brightness over time and its largest step (flicker), share of near-black pixels, parallax
# (how fast the near ground moves on screen against the far ground, from optical flow), and a contact sheet.
# usage: python film_check.py FRAMES_DIR SHEET.jpg [n_frames]
import sys, glob, json, cv2, numpy as np
d, sheet = sys.argv[1], sys.argv[2]; fs = sorted(glob.glob(f"{d}/c_*.png")); n = len(fs)
mean, black = [], []
for f in fs:
    g = cv2.imread(f, cv2.IMREAD_GRAYSCALE).astype(np.float32); mean.append(float(g.mean())); black.append(float((g < 8).mean()))
mean = np.array(mean); step = np.abs(np.diff(mean))
res = {"frames": n, "mean_first": round(mean[0], 1), "mean_last": round(mean[-1], 1), "largest_brightness_step": round(float(step.max()), 2), "at_frame": int(step.argmax()),
       "median_step": round(float(np.median(step)), 3), "black_share_first": round(black[0], 3), "black_share_last": round(black[-1], 3), "black_share_max": round(max(black), 3)}
# parallax: horizontal flow in bands of the frame (near ground at the bottom, far ground just under the horizon), frames a and a+1
def flow(a):
    A = cv2.imread(fs[a], cv2.IMREAD_GRAYSCALE); B = cv2.imread(fs[a + 1], cv2.IMREAD_GRAYSCALE)
    F = cv2.calcOpticalFlowFarneback(A, B, None, 0.5, 4, 25, 3, 7, 1.5, 0); H = A.shape[0]
    bands = {}
    for name, (y0, y1) in {"bottom (2-4 m)": (0.88, 0.98), "low (5-10 m)": (0.66, 0.78), "mid (15-40 m)": (0.48, 0.56), "far (60 m+)": (0.38, 0.43)}.items():
        fx = F[int(y0 * H):int(y1 * H), :, 0]; bands[name] = round(float(np.median(fx)), 2)
    return bands
res["flow_px_per_frame"] = {str(a): flow(a) for a in (10, 60, 110) if a + 1 < n}
print(json.dumps(res, indent=1))
k = min(12, n); idx = np.linspace(0, n - 1, k).astype(int); th = []
for i in idx:
    im = cv2.resize(cv2.imread(fs[i]), (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{i / 24:.2f} s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA); th.append(im)
rows = [np.hstack(th[r * 6:(r + 1) * 6]) for r in range(int(np.ceil(k / 6)))]
cv2.imwrite(sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92]); json.dump(res, open(sheet.rsplit(".", 1)[0] + ".json", "w"), indent=1)
