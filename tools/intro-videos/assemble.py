# usage: python assemble.py GOAL VIDEO OUT  (reads lines.json, plan in PLANS, voice wavs, optional words.json)
import json, os, re, subprocess, sys
import numpy as np, soundfile as sf

S = os.path.dirname(os.path.abspath(__file__))
VOICE = os.environ.get("VOICE", "/home/user/parallax/review/v2/voice")
PLANS = {  # line id -> start time in the video (s)
    "moon":   {"m1": 0.4, "m2": 5.6, "m3": 10.0, "m4": 12.65},
    "coral":  {"c1": 0.4, "c2": 4.4, "c3": 11.0, "c4": 14.3},
    "fusion": {"f1": 0.4, "f2": 7.4, "f3": 12.7},
    "mars":    {"ma1": 0.3, "ma2": 3.4, "ma3": 7.0, "ma4": 10.6},
    "water":   {"w1": 0.3, "w3": 5.6, "w4": 10.5},
    "malaria": {"ml1": 0.4, "ml2": 4.75, "ml3": 7.6, "ml4": 12.5},
    "alz":     {"a1": 0.3, "a2": 5.2, "a3": 9.2, "a4": 14.1},
    "cancer":  {"k1": 0.3, "k2": 3.2, "k3": 7.1, "k4": 11.9},
    "hiv":     {"h1": 0.3, "h2": 3.4, "h3": 9.3},
    "spine":   {"s1": 0.3, "s2": 4.2, "s3": 7.7},
    "grid":    {"g1": 0.3, "g2": 4.0, "g3": 8.2},
    "carbon":  {"cr1": 0.3, "cr2": 5.6, "cr3": 10.3},
    "t1d":     {"d1": 0.3, "d2": 4.3, "d3": 8.6},
    "quantum": {"q1": 0.3, "q2": 4.6, "q3": 8.9},
}
RETIME = {"moon": [(0, 10, 1.5), (10, None, 0.75)], "fusion": [(0, 6, 1.5), (6, None, 1.0)], "spine": [(0, 8, 1.3), (8, None, 1.0)], "quantum": [(0, 10, 1.4), (10, None, 0.75)]}   # (from, to, speed) on the raw clip
TAILS = {"moon": 1.7, "coral": 0.8, "fusion": 2.6, "mars": 1.0, "water": 0.9, "malaria": 0.9, "alz": 1.0, "cancer": 1.3, "hiv": 1.3, "spine": 2.1, "grid": 0.7, "carbon": 0.7, "t1d": 1.1, "quantum": 2.1}
SHOW = {"twenty twenty-three": "2023", "eighty-four percent": "84%", "fourteen": "14", "two point two billion": "2.2 billion", "six hundred thousand": "600,000", "fifty-seven million": "57 million", "ten million": "10 million", "twenty tonnes": "20 tonnes", "forty million": "40 million", "fifteen million": "15 million", "forty billion": "40 billion", "eight million": "8 million", "type one": "type 1", "one point two five million": "1.25 million", "seven hundred million": "700 million", "forty-three million": "43 million", "a hundred thousand": "100,000", "seventeen": "17", "ninety-nine percent": "99%", "six point seven million": "6.7 million"}
MAXC = 28
PHR = {"m1": "A base on the Moon | would run on sunlight.",
       "m2": "Then the long night comes, | about fourteen days, | and the panels go dark.",
       "m3": "Small landers survived it | by shutting down.",
       "m4": "No base with people inside | has ever made it through one.",
       "c1": "Coral reefs shelter about | a quarter of all ocean life.",
       "c2": "Since twenty twenty-three, bleaching heat | has hit about eighty-four percent of them.",
       "c3": "Scientists are breeding corals | that handle heat better.",
       "c4": "Can they keep up?",
       "f1": "Fusion, the power source | of the Sun, can happen | in machines like this.",
       "f2": "No magnetic fusion machine | has yet made more fusion energy | than the heat put in.",
       "f3": "The machines built | to pass that line | are still under construction.",
       "ma1": "No human has ever travelled | farther than the Moon.",
       "ma2": "To live on Mars, we would | have to land heavy cargo there.",
       "ma3": "The heaviest Mars landings | so far are about one tonne.",
       "ma4": "A base needs twenty tonnes or more, | and parachutes don't scale up.",
       "w1": "About two point two billion people | still lack safely managed | drinking water.",
       "w3": "Cheap clay pot filters | remove most bacteria, | but too few viruses.",
       "w4": "Better low-cost filters | look promising in labs, | but are unproven in homes.",
       "ml1": "Malaria killed about | six hundred thousand people | in twenty twenty-three.",
       "ml2": "Most were children under five.",
       "ml3": "Bed nets carry insecticide, | but the mosquitoes keep | evolving resistance.",
       "ml4": "Newer nets work better. | Can they stay ahead?",
       "a1": "About fifty-seven million people | live with dementia, | mostly from Alzheimer's.",
       "a2": "In the brain, sticky | amyloid plaques build up | between nerve cells.",
       "a3": "New drugs clear them, | but slow decline only by about | a quarter to a third.",
       "a4": "None has stopped it.",
       "k1": "Cancer kills about | ten million people a year.",
       "k2": "Most cancers have | no screening test, | so many are found late.",
       "k3": "An early tumour may leave | only a few pieces of DNA | in a tube of blood.",
       "k4": "Blood tests that search | for them haven't yet | been shown to save lives.",
       "h2": "Daily pills keep it in check, | but the virus hides | in resting cells.",
       "h3": "Stop the pills, and it comes back. | No test can find | every hidden copy.",
       "s2": "There is still no treatment | that repairs the damaged cord.",
       "s3": "Implanted stimulators help | some people stand and take steps, | but results vary.",
       "cr1": "Each year, humans put about | forty billion tonnes | of carbon dioxide into the air.",
       "cr2": "Climate targets assume | billions of tonnes must | also be pulled back out."}

goal, video, out = sys.argv[1:4]
lines = dict(json.load(open(os.environ.get("LINES", os.path.join(S, "lines.json"))))[goal])
words = json.load(open(os.environ.get("WORDS", os.path.join(S, "words.json")))) if os.path.exists(os.environ.get("WORDS", os.path.join(S, "words.json"))) else {}
rawdur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]))
segs = [(a, b if b is not None else rawdur, sp) for a, b, sp in RETIME.get(goal, [(0, None, 1.0)])]
def speech_span(x, sr):
    e = np.abs(x); thr = 0.02 * e.max(); idx = np.nonzero(e > thr)[0]
    return idx[0] / sr, idx[-1] / sr

vdur = sum((b - a) / sp for a, b, sp in segs); TAIL = TAILS.get(goal, 0.7); dur = vdur + TAIL

def phrases(text):
    ws = text.split(); out = []; cur = []
    for w in ws:
        trial = " ".join(cur + [w])
        if cur and len(shown(trial)) > MAXC:
            out.append(cur); cur = [w]
        else: cur.append(w)
        if w.endswith(",") and len(shown(" ".join(cur))) > 12: out.append(cur); cur = []
    if cur: out.append(cur)
    return out

SMALL = {"the","a","an","of","to","and","in","on","by","for","its","their","but","that","with","than","are","is","has","can","be","yet"}
def autosplit(text):
    import itertools
    w = text.split(); n = len(w); best = None
    for k in range(0, 3):
        for cut in itertools.combinations(range(1, n), k):
            b = (0,) + cut + (n,); parts = [w[x:y] for x, y in zip(b, b[1:])]
            L = [len(shown(" ".join(p))) for p in parts]
            sc = sum(40 * max(0, l - MAXC) for l in L) + (max(L) - min(L)) * 0.5 + 6 * k
            sc -= sum(8 for p in parts[:-1] if p[-1][-1] in ",.?")
            sc += sum(25 for p in parts[:-1] if p[-1].lower().strip(",.") in SMALL)
            sc += sum(30 for p in parts if len(p) == 1)
            sc += sum(40 for p in parts for x in p[:-1] if x[-1] in ".?")
            if best is None or sc < best[0]: best = (sc, parts)
    return best[1]

def shown(p):
    for k, v in SHOW.items(): p = re.sub(re.escape(k), v, p, flags=re.I)
    return p

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

# ---- voice track and caption events
if goal not in PLANS:
    order = [lid for lid, _ in json.load(open(os.environ.get("LINES", os.path.join(S, "lines.json"))))[goal]]
    at, plan = 0.3, {}
    for lid in order:
        x_, r_ = sf.read(os.path.join(VOICE, f"{lid}.wav"), dtype="float32"); a_, b_ = speech_span(x_, r_)
        plan[lid] = round(at - a_, 3); at = at - a_ + b_ + 0.35
    PLANS[goal] = plan; end_speech = at - 0.35
    TAIL = max(0.7, end_speech + 0.6 - vdur); dur = vdur + TAIL
sr = 24000; track = np.zeros(int((dur + 1) * sr), np.float32); events = []
for lid, at in PLANS[goal].items():
    x, r = sf.read(os.path.join(VOICE, f"{lid}.wav"), dtype="float32"); assert r == sr
    i = int(at * sr); track[i:i + len(x)] += x[: len(track) - i]
    s0, s1 = speech_span(x, sr)
    ph = [p.split() for p in PHR[lid].split("|")] if lid in PHR else autosplit(lines[lid])
    assert " ".join(sum(ph, [])) == lines[lid], (lid, PHR[lid])
    nwords = sum(len(p) for p in ph)
    wt = words.get(lid)
    k = 0
    for j, p in enumerate(ph):
        if wt and len(wt) == len(lines[lid].split()):
            a = wt[k][1]; b = wt[k + len(p) - 1][2]
        else:  # share the speech span by characters
            tot = sum(len(" ".join(q)) for q in ph); pre = sum(len(" ".join(q)) for q in ph[:j])
            a = s0 + (s1 - s0) * pre / tot; b = s0 + (s1 - s0) * (pre + len(" ".join(p))) / tot
        k += len(p)
        end = (at + b + 0.25) if j < len(ph) - 1 else (at + s1 + 0.45)
        events.append((at + a - 0.05, end, shown(" ".join(p)).rstrip(",")))
for n in range(len(events) - 1):  # no overlap
    events[n] = (events[n][0], min(events[n][1], events[n + 1][0]), events[n][2])
vw = os.path.join(S, f"{goal}_voice.wav"); sf.write(vw, track[: int(dur * sr)], sr)

# ---- subtitles (template: Inter Display Medium 58, margins L80 R170 bottom 420, outline 3.6, shadow 2.4)
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Sub,Inter Display Medium,58,&H00FFFFFF,&H00FFFFFF,&H64000000,&H78000000,0,0,0,0,100,100,0,0,1,3.6,2.4,2,80,170,420,1",
       "Style: Label,Inter Display Medium,32,&H10FFFFFF,&H10FFFFFF,&H60000000,&H00000000,0,0,0,0,100,100,1,0,1,2.2,0,9,0,48,120,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for a, b, t in events: ass.append(f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\fad(80,80)}}{t}")
ass.append(f"Dialogue: 0,{ts(0)},{ts(dur)},Label,,0,0,0,,AI-generated")
ap = os.path.join(S, f"{goal}.ass"); open(ap, "w").write("\n".join(ass))

# ---- mix: model score ducked to 30% under the voice, voice at 1.0; scale to 1080x1920
has_audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip()
vparts = "".join(f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp}[s{i}];" for i, (a, b, sp) in enumerate(segs))
vparts += "".join(f"[s{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,framerate=fps=24,fps=24[rt];"
fc = vparts + f"[rt]tpad=stop_mode=clone:stop={int(round(TAIL*24))+2},scale=1080:1920:flags=lanczos,setsar=1,ass=" + ap + "[v];"
if has_audio:
    fc += (f"[0:a]atrim=0:{vdur},aresample=48000,volume=0.55,apad=pad_dur={TAIL},afade=t=out:st={dur-1.2}:d=1.2[bg];"
           "[1:a]aresample=48000,asplit=2[vo][sc];"
           "[bg][sc]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[duck];"
           "[duck][vo]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
else:
    fc += "[1:a]aresample=48000,loudnorm=I=-16:TP=-1.5,aresample=48000[a]"
cmd = ["ffmpeg", "-v", "error", "-y", "-i", video, "-i", vw, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
       "-movflags", "+faststart", "-t", f"{dur:.3f}", out]
subprocess.run(cmd, check=True)
print("events:"); [print(f"  {a:5.2f}-{b:5.2f}  {t}") for a, b, t in events]
