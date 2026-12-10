# Side-by-side sheet: our frame against real Apollo surface photographs (NASA, public domain), whole and at 1:1.
# usage: python film_sheet.py OUT.jpg OURS.png[,more.png] REF_DIR "ours crops x,y;x,y;x,y" "ref1.jpg:x,y;ref2.jpg:x,y;ref3.jpg:x,y" "full refs a.jpg,b.jpg,c.jpg" [title]
import os, sys, cv2, numpy as np
out, ours, rdir, oc, rc, fr = sys.argv[1:7]; title = sys.argv[7] if len(sys.argv) > 7 else ""
OL = [cv2.imread(p) for p in ours.split(",")]; O = OL[0]; C = 400; H = 1000
def nine16(img):
    h, w = img.shape[:2]; tw = int(h * 9 / 16); x0 = (w - tw) // 2; return img[:, x0:x0 + tw]
def lab(img, t):
    img = img.copy(); cv2.rectangle(img, (0, 0), (img.shape[1], 30), (0, 0, 0), -1); cv2.putText(img, t, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA); return img
NAMES = os.environ.get("NAMES", "OURS day|OURS dusk, shadows sweeping|OURS dusk, last light on the base|OURS night").split("|")
top = [lab(cv2.resize(o, (int(H * o.shape[1] / o.shape[0]), H), interpolation=cv2.INTER_AREA), NAMES[k] + " (render)") for k, o in enumerate(OL)]
for f in fr.split(","):
    R = nine16(cv2.imread(f"{rdir}/{f}")); top.append(lab(cv2.resize(R, (int(H * R.shape[1] / R.shape[0]), H), interpolation=cv2.INTER_AREA), "REAL " + f.split(".")[0].upper() + " (9:16 cut)"))
row1 = np.hstack(top)
crops = []
for k, xy in enumerate(oc.split(";")):
    x, y = (int(v) for v in xy.split(",")); crops.append(lab(O[y:y + C, x:x + C], os.environ.get("CROPNAMES", "OURS day 1:1 #1|OURS day 1:1 #2|OURS day 1:1 #3").split("|")[k]))
for item in rc.split(";"):
    f, xy = item.split(":"); x, y = (int(v) for v in xy.split(",")); R = cv2.imread(f"{rdir}/{f}"); crops.append(lab(R[y:y + C, x:x + C], "REAL 1:1 " + f.split(".")[0].upper()))
row2 = np.hstack(crops)
W = max(row1.shape[1], row2.shape[1]); pad = lambda r: np.hstack([r, np.zeros((r.shape[0], W - r.shape[1], 3), np.uint8)])
sheet = np.vstack([pad(row1), np.zeros((12, W, 3), np.uint8), pad(row2)])
if title: sheet = np.vstack([lab(np.zeros((34, W, 3), np.uint8), title), sheet])
cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 92]); print(out, sheet.shape)
