# Checks on a finished clip's frames: brightness over time and its largest step (flicker), share of near-black pixels, parallax
# (how fast the near ground moves on screen against the far ground, from optical flow), and a contact sheet.
# usage: python film_check.py FRAMES_DIR SHEET.jpg [LINEAR_DIR with the frames' json]
# Round 2: flow is measured only where the picture has texture (black areas give no motion to measure), the camera's own motion is read from the
# render's records, and the near-black share is counted below the skyline (the ground), not in the black sky.
import os, sys, glob, json, cv2, numpy as np
d, sheet = sys.argv[1], sys.argv[2]; fs = sorted(glob.glob(f"{d}/c_*.png")); n = len(fs)
mean, black = [], []
for f in fs:
    g = cv2.imread(f, cv2.IMREAD_GRAYSCALE).astype(np.float32); mean.append(float(g.mean())); black.append(float((g < 8).mean()))
mean = np.array(mean); step = np.abs(np.diff(mean))
res = {"frames": n, "mean_first": round(mean[0], 1), "mean_last": round(mean[-1], 1), "largest_brightness_step": round(float(step.max()), 2), "at_frame": int(step.argmax()),
       "median_step": round(float(np.median(step)), 3), "black_share_first": round(black[0], 3), "black_share_last": round(black[-1], 3), "black_share_max": round(max(black), 3)}
# parallax: horizontal flow in bands of the frame, frames a and a+1, over pixels with texture only
def flow(a):
    A = cv2.imread(fs[a], cv2.IMREAD_GRAYSCALE); B = cv2.imread(fs[a + 1], cv2.IMREAD_GRAYSCALE)
    F = cv2.calcOpticalFlowFarneback(A, B, None, 0.5, 4, 25, 3, 7, 1.5, 0); H = A.shape[0]
    gx = cv2.Sobel(cv2.GaussianBlur(A, (0, 0), 1.5).astype(np.float32), cv2.CV_32F, 1, 0); gy = cv2.Sobel(cv2.GaussianBlur(A, (0, 0), 1.5).astype(np.float32), cv2.CV_32F, 0, 1)
    tex = (np.hypot(gx, gy) > 12) & (A > 10); bands = {}
    for name, (y0, y1) in {"bottom (2-4 m)": (0.88, 0.98), "low (5-10 m)": (0.66, 0.78), "mid (15-40 m)": (0.48, 0.56), "far (60 m+)": (0.36, 0.44)}.items():
        sl = slice(int(y0 * H), int(y1 * H)); m = tex[sl]
        bands[name] = round(float(np.median(F[sl][:, :, 0][m])), 2) if m.sum() > 200 else None
    m = tex; bands["whole frame, textured pixels"] = round(float(np.median(np.hypot(F[:, :, 0], F[:, :, 1])[m])), 2) if m.sum() > 200 else None
    return bands
res["flow_px_per_frame"] = {str(a): flow(a) for a in (10, 60, 110) if a + 1 < n}
lin = sys.argv[3] if len(sys.argv) > 3 else None
if lin:
    J = {int(os.path.basename(p)[2:6]): json.load(open(p)) for p in glob.glob(f"{lin}/f_*.json")}
    def cm(a):
        if a in J and a + 1 in J: return {"metres_per_frame": round(float(np.linalg.norm(np.array(J[a + 1]["cam"]) - np.array(J[a]["cam"]))), 4), "yaw_deg_per_frame": round(J[a + 1].get("cam_yaw", 0) - J[a].get("cam_yaw", 0), 3)}
    res["camera_motion"] = {str(a): cm(a) for a in (10, 60, 110)}
# near-black share below the skyline (the skyline row found per column as the first row from the top that is not black, then smoothed)
dk = []
for f in fs:
    g = cv2.imread(f, cv2.IMREAD_GRAYSCALE); H, W = g.shape; nb = g >= 8; top = np.where(nb.any(0), nb.argmax(0), H); sky_row = int(np.percentile(top, 60)) + 20
    dk.append(float((g[sky_row:] < 8).mean()))
res["ground_share_under_8"] = {"max": round(max(dk), 3), "at_frame": int(np.argmax(dk)), "first": round(dk[0], 3), "last": round(dk[-1], 3)}
print(json.dumps(res, indent=1))
k = min(12, n); idx = np.linspace(0, n - 1, k).astype(int); th = []
for i in idx:
    im = cv2.resize(cv2.imread(fs[i]), (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{i / 24:.2f} s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA); th.append(im)
rows = [np.hstack(th[r * 6:(r + 1) * 6]) for r in range(int(np.ceil(k / 6)))]
cv2.imwrite(sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92]); json.dump(res, open(sheet.rsplit(".", 1)[0] + ".json", "w"), indent=1)
