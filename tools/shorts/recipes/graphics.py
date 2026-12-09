# Recipe "graphics": the approved graphics drawn over the moving shot (output frame, 1080x1920): study clipping, counter,
# timeline, chart. Thin type, light on the picture, never on black and never in a dark card; drawn at twice the size and
# scaled down so edges stay clean. Everything shown comes from the line's own source (the plan's claims).
# Specs (in a shot's "recipes" list; y is the top of the graphic as a share of the frame height, kept clear of the subtitles):
#   {"kind": "graphics", "type": "clipping", "venue": "Nature Communications · 2024", "title": "...", "authors": "Humanes et al.",
#    "text": "sentence from the source", "mark": "part of text to highlight", "y": 0.2}
#   {"kind": "graphics", "type": "counter", "to": 84, "from": 0, "suffix": "%", "note": "of reef area · NOAA Coral Reef Watch", "y": 0.24}
#   {"kind": "graphics", "type": "timeline", "points": [["2024", "cancelled"], ["2027", "planned"]], "y": 0.22}
#   {"kind": "graphics", "type": "chart", "x": ["2002", "2016"], "v": [0, 45], "suffix": "%", "note": "...", "y": 0.2}
#   {"kind": "graphics", "type": "date", "dates": "<file written by a made plate>", "y": 0.2}  (the plate's date for each frame)
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, S = 1080, 1920, 2
FONTS = ["/usr/share/fonts/opentype/inter/", "/usr/share/fonts/truetype/inter/"]
def font(name, px):
    for d in FONTS:
        for ext in (".otf", ".ttf"):
            if os.path.exists(d + name + ext): return ImageFont.truetype(d + name + ext, int(px * S))
    raise FileNotFoundError(name)
ease = lambda x: (lambda c: c * c * (3 - 2 * c))(max(0.0, min(1.0, x)))
WHITE = (255, 255, 255)


def wrap(d, text, f, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur: cur = t
        else: out.append(cur); cur = w
    return out + ([cur] if cur else [])


def shadowed(layer, r=10, a=0.55):
    """a soft shadow under light type so it reads on bright ground; no card"""
    al = layer.split()[3].filter(ImageFilter.GaussianBlur(r * S)).point(lambda v: int(v * a))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0)); sh.putalpha(al)
    return Image.alpha_composite(sh, layer)


def _month(x):
    """'Jan 2023' or '2023-01-01' -> '2023-01-01'"""
    m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    p = x.split()
    return f"{p[1]}-{m.index(p[0][:3]) + 1:02d}-01" if len(p) == 2 and p[0][:3] in m else x


class Graphics:
    def __init__(self, spec, n, plate_t0=None):
        self.s = spec; self.n = n; self.t0 = plate_t0
        if spec["type"] == "date" and spec.get("range"):          # a date running evenly from the first to the last through the shot
            a, b = [np.datetime64(_month(x)) for x in spec["range"]]; m = max(1, n - 1)
            self.dates = [str(a + int(round((b - a).astype(int) * i / m))) for i in range(n)]; self.t0 = 0
        elif spec["type"] == "date":
            self.dates = open(spec["dates"]).read().split()

    def layer(self, i):
        s = self.s; t = i / 24.0; dur = self.n / 24.0; L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        fade = ease(t / 0.35) * ease((dur - t) / 0.25); y0 = int(s.get("y", 0.2) * H * S); x0 = int(90 * S)
        typ = s["type"]
        if typ == "counter":
            u = ease((t - 0.15) / max(0.6, dur * 0.55)); v = s.get("from", 0) + (s["to"] - s.get("from", 0)) * u
            txt = f"{v:.0f}{s.get('suffix', '')}"; f = font("Inter-ExtraLight", 300)
            d.text((x0 - 12 * S, y0), txt, font=f, fill=WHITE)
            if s.get("note"): d.text((x0, y0 + int(330 * S)), s["note"], font=font("Inter-Regular", 38), fill=(255, 255, 255, 235))
            L = shadowed(L)
        elif typ == "date":
            k = min(len(self.dates) - 1, int(round((self.t0 or 0) * 24)) + i); dt = np.datetime64(self.dates[k])
            mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(str(dt)[5:7]) - 1]
            d.text((x0, y0), f"{mon} {str(dt)[:4]}", font=font("Inter-Light", 92), fill=WHITE)
            if s.get("note"): d.text((x0 + 4 * S, y0 + int(118 * S)), s["note"], font=font("Inter-Regular", 36), fill=(255, 255, 255, 235))
            L = shadowed(L)
        elif typ == "timeline" and not any(p[0] for p in s["points"]):      # steps with no dates: a short vertical list, one after another
            fw = font("Inter-Light", 58); span = max(0.8, dur * 0.7); n_ = len(s["points"])
            for k, (_, word) in enumerate(s["points"]):
                a = ease((t - 0.2 - k * span / n_) / 0.4)
                if a <= 0: continue
                c = (255, 255, 255, int(255 * a)); yy = y0 + k * int(110 * S); xx = x0 + int((1 - a) * 30 * S)
                d.ellipse([xx, yy + 26 * S, xx + 20 * S, yy + 46 * S], outline=c, width=int(3 * S))
                if k: d.line([(xx + 10 * S, yy - 56 * S), (xx + 10 * S, yy + 20 * S)], fill=c, width=int(2 * S))
                d.text((xx + 50 * S, yy), word, font=fw, fill=c)
            L = shadowed(L)
        elif typ == "timeline":
            pts = s["points"]; xa, xb = 230 * S, (W - 230) * S; yl = y0 + int(120 * S)
            span = max(0.8, dur * 0.7)
            for k, (yr, word) in enumerate(pts):
                x = xa + (xb - xa) * (k / max(1, len(pts) - 1)); a = ease((t - 0.2 - k * span / len(pts)) / 0.4)
                if a <= 0: continue
                c = (255, 255, 255, int(255 * a))
                if k > 0:
                    xp = xa + (xb - xa) * ((k - 1) / max(1, len(pts) - 1)); d.line([(xp + 18 * S, yl), (xp + 18 * S + (x - xp - 36 * S) * a, yl)], fill=c, width=int(3 * S))
                d.ellipse([x - 12 * S, yl - 12 * S, x + 12 * S, yl + 12 * S], outline=c, width=int(3 * S))
                fy = font("Inter-Light", 84)
                if yr: tw = d.textlength(yr, font=fy); d.text((x - tw / 2, y0 - 20 * S), yr, font=fy, fill=c)
                fw = font("Inter-Regular", 40); tw = d.textlength(word, font=fw); d.text((x - tw / 2, yl + 34 * S), word, font=fw, fill=c)
            L = shadowed(L)
        elif typ == "chart":
            xa, xb = x0 + 60 * S, (W - 220) * S; ya, yb = y0 + int(560 * S), y0 + int(120 * S)   # value 0 at ya, top of scale at yb
            top = s.get("max", 50); v = s["v"]; u = ease((t - 0.2) / max(0.8, dur * 0.6))
            pts = [(xa + (xb - xa) * k / (len(v) - 1), ya - (ya - yb) * val / top) for k, val in enumerate(v)]
            d.line([(xa, ya), (xb, ya)], fill=(255, 255, 255, 170), width=int(2 * S))
            # the line grows from the first point to the last
            seg = u * (len(pts) - 1); k = int(min(seg, len(pts) - 2)); fr = seg - k
            path = pts[:k + 1] + [(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * fr, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * fr)]
            d.line(path, fill=WHITE, width=int(5 * S), joint="curve")
            cur = path[-1]; val = v[k] + (v[k + 1] - v[k]) * fr
            d.ellipse([cur[0] - 11 * S, cur[1] - 11 * S, cur[0] + 11 * S, cur[1] + 11 * S], fill=WHITE)
            fv = font("Inter-Light", 110); txt = f"{val:.0f}{s.get('suffix', '')}"; d.text((min(cur[0] - d.textlength(txt, font=fv) / 2, xb - d.textlength(txt, font=fv)), cur[1] - 150 * S), txt, font=fv, fill=WHITE)
            fx = font("Inter-Regular", 40)
            for (px, _), lab in zip(pts, s["x"]):
                tw = d.textlength(lab, font=fx); d.text((px - tw / 2, ya + 20 * S), lab, font=fx, fill=WHITE)
            if s.get("note"):
                for j, ln in enumerate(wrap(d, s["note"], fx, xb - xa)): d.text((xa, ya + 80 * S + j * 52 * S), ln, font=fx, fill=(255, 255, 255, 235))
            L = shadowed(L)
        elif typ == "bars":
            items = s["items"]; top = max(v for _, v in items) * 1.15; xa, xb = x0 + 40 * S, (W - 130) * S; ya = y0 + int(560 * S); hmax = int(420 * S)
            bw = (xb - xa) / len(items) * 0.55; fl, fv = font("Inter-Regular", 40), font("Inter-Light", 96)
            d.line([(xa, ya), (xb, ya)], fill=(255, 255, 255, 170), width=int(2 * S))
            for k, (lab, val) in enumerate(items):
                u = ease((t - 0.2 - k * 0.5) / 0.7)
                if u <= 0: continue
                cx = xa + (xb - xa) * (k + 0.5) / len(items); h = hmax * val / top * u
                d.rectangle([cx - bw / 2, ya - h, cx + bw / 2, ya], fill=(255, 255, 255, int(70 + 150 * (k == len(items) - 1))))
                txt = f"{val * u:.0f}%" if s.get("unit", "").startswith("%") else f"{val * u:.0f}"; tw = d.textlength(txt, font=fv)
                d.text((cx - tw / 2, ya - h - 120 * S), txt, font=fv, fill=WHITE)
                tw = d.textlength(lab, font=fl); d.text((cx - tw / 2, ya + 20 * S), lab, font=fl, fill=WHITE)
            if s.get("note"): d.text((xa, ya + 80 * S), s["note"], font=fl, fill=(255, 255, 255, 235))
            L = shadowed(L)
        elif typ == "clipping":
            # the real page: paper, the venue and title as published, the key sentence highlighted as it is read
            cw = int(880 * S); pad = int(48 * S); fv, ft, fa, fb = font("Inter-Medium", 30), font("Inter-SemiBold", 46), font("Inter-Regular", 30), font("Inter-Regular", 38)
            tl = wrap(d, s["title"], ft, cw - 2 * pad); bl = wrap(d, s.get("text", ""), fb, cw - 2 * pad)
            vl = wrap(d, s["venue"].upper(), fv, cw - 2 * pad)
            body_is_title = not s.get("text")                     # a page whose own words are only its title: the mark goes on the title
            if body_is_title: bl, tl, fb = tl, [], ft
            ch = pad * 2 + len(vl) * int(40 * S) + len(tl) * int(58 * S) + int(52 * S) + int(26 * S) + len(bl) * int(58 * S)
            card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
            cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=int(6 * S), fill=(247, 245, 240, 255))
            y = pad
            for ln in vl: cd.text((pad, y), ln, font=fv, fill=(120, 116, 110)); y += int(40 * S)
            y += int(12 * S)
            for ln in tl: cd.text((pad, y), ln, font=ft, fill=(25, 25, 28)); y += int(58 * S)
            if not body_is_title: cd.text((pad, y + 6 * S), s.get("authors", ""), font=fa, fill=(110, 106, 100)); y += int(52 * S) + int(26 * S)
            # highlight sweeps along the marked words
            mark = s.get("mark", ""); full = " ".join(bl); m0 = full.find(mark) if mark else -1; m1 = m0 + len(mark)
            hu = ease((t - 0.5) / max(0.6, dur * 0.45)); pos = 0
            for ln in bl:
                a, b = pos, pos + len(ln)
                if m0 >= 0 and hu > 0:
                    h0, h1 = max(a, m0), min(b, m0 + (m1 - m0) * hu)
                    if h1 > h0:
                        xh0 = pad + cd.textlength(ln[:h0 - a], font=fb); xh1 = pad + cd.textlength(ln[:int(h1) - a], font=fb)
                        cd.rectangle([xh0 - 4 * S, y + 2 * S, xh1 + 4 * S, y + 50 * S], fill=(255, 226, 120, 255))
                cd.text((pad, y), ln, font=fb, fill=(25, 25, 28) if body_is_title else (35, 35, 38)); y += int(58 * S if body_is_title else 56 * S); pos = b + 1
            if body_is_title: cd.text((pad, y + 14 * S), s.get("authors", ""), font=fa, fill=(110, 106, 100))
            # a slow drift and a small tilt, like paper laid over the picture
            card = card.rotate(-1.2 + 0.6 * (t / max(dur, 1e-3)), resample=Image.BICUBIC, expand=True)
            sh = Image.new("RGBA", card.size, (0, 0, 0, 0)); sh.putalpha(card.split()[3].filter(ImageFilter.GaussianBlur(18 * S)).point(lambda v: int(v * 0.5)))
            xo = int((W * S - card.size[0]) / 2); yo = y0 + int((1 - ease(t / 0.45)) * 40 * S)
            L.alpha_composite(sh, (xo + 8 * S, yo + 14 * S)); L.alpha_composite(card, (xo, yo))
        L = L.resize((W, H), Image.LANCZOS)
        if fade < 1:
            a = L.split()[3].point(lambda v: int(v * fade)); L.putalpha(a)
        return L

    def output(self, fr, i):
        L = self.layer(i); a = np.asarray(L, np.float32) / 255
        out = fr.astype(np.float32) * (1 - a[..., 3:4]) + a[..., :3] * 255 * a[..., 3:4]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)
