# Narration, its check, and the timing of the whole video.
# usage: python voice.py PLAN.json OUT_DIR
# 1. Each line's "say" is spoken by Kokoro (template voice) into OUT_DIR/voice/<line>.wav.
# 2. A speech recogniser (faster-whisper, numerals suppressed so numbers come back as words) transcribes each file;
#    every script word must come back (RULES.md: "crewed" came back as "crude"). Word timings go to voice/words.json.
# 3. Layout: lines are placed one after another; each line's shots share the time until the next line starts; cuts land
#    a moment before a line's first word. Writes OUT_DIR/plan.resolved.json (make_video.py's plan) and OUT_DIR/voice_report.json.
# Exit code 1 if a hard check fails (a word not recognised, the length outside 20-25 s, the hook too late).
import json, os, re, sys, difflib, urllib.request
import numpy as np, soundfile as sf
from common import load_plan, load_template, resolved_path, anchor

KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def models_dir():
    d = os.environ.get("KOKORO_DIR") or os.path.expanduser("~/.cache/kokoro"); os.makedirs(d, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(d, f)
        if not os.path.exists(p):
            print("[voice] downloading", f, flush=True); urllib.request.urlretrieve(KOKORO_URL + f, p + ".part"); os.replace(p + ".part", p)
    return d


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def norm_tokens(text):
    text = text.replace("|", " ").replace("’", "'").lower()
    text = re.sub(r"[-–—/]", " ", text)
    return [t for t in (re.sub(r"[^a-z0-9']", "", w).strip("'") for w in text.split()) if t]


ROMAN = {"ii": "two", "iii": "three", "iv": "four"}


def same(a, b):
    a, b = ROMAN.get(a, a).replace("'", ""), ROMAN.get(b, b).replace("'", "")
    if a == b or (a.endswith("s") and a[:-1] == b) or (b.endswith("s") and b[:-1] == a): return True      # a possessive the recogniser drops ("moon's" / "moon")
    if len(a) > 3 and len(b) > 3 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.85: return True   # metres / meters
    return {a, b} in ({"ok", "okay"},)


def phrases_of(say, max_chars, times, min_dur, tail, show=None):
    """subtitle phrases for one line, chosen with the real word timings: each phrase fits one line (max_chars) and stays on screen
    at least min_dur; breaks after a comma are preferred, breaks after a small word avoided; a '|' in the script is a preferred break."""
    hints = set(); words = []
    for part in say.split("|"):
        words += part.split(); hints.add(len(words))
    hints.discard(len(words))
    n = len(words); best = None; locked = set()
    low = [w.lower().strip(",.;:!?") for w in words]
    for key in (show or {}):                                                 # never split inside words that are shown as one thing ("twenty twenty-three" -> 2023)
        kw = key.lower().split()
        for i in range(n - len(kw) + 1):
            if low[i:i + len(kw)] == kw: locked |= set(range(i + 1, i + len(kw)))
    def shown(p):
        for k, v in (show or {}).items(): p = re.sub(re.escape(k), v, p, flags=re.I)
        return p
    for k in range(0, min(3, n)):
        for cut in __import__("itertools").combinations([c for c in range(1, n) if c not in locked], k):
            b = (0,) + cut + (n,)
            parts = [" ".join(words[x:y]) for x, y in zip(b, b[1:])]
            durs = [(times[y][1] if y < n else times[-1][2] + tail) - times[x][1] for x, y in zip(b, b[1:])]
            score = sum(10 * max(0, len(shown(p)) - max_chars) for p in parts) + sum(400 * max(0.0, min_dur - d) for d in durs)
            score += 0.2 * max(len(p) for p in parts) + 3 * (len(parts) - 1)
            score -= sum(6 for p in parts[:-1] if p.endswith(",")) + sum(4 for c in cut if c in hints)
            score += sum(30 for p in parts[:-1] if p.split()[-1].lower().strip(",") in ("the", "a", "an", "of", "to", "and", "in", "on", "by", "for", "its", "their", "his", "her"))
            if best is None or score < best[0]: best = (score, parts)
    return best[1]


def main():
    plan = load_plan(sys.argv[1]); out = sys.argv[2]; T = load_template()
    vdir = os.path.join(out, "voice"); os.makedirs(vdir, exist_ok=True)
    V, TM, WD = T["voice"], T["timing"], T["words"]
    from kokoro_onnx import Kokoro
    from faster_whisper import WhisperModel
    md = models_dir(); tts = Kokoro(os.path.join(md, "kokoro-v1.0.onnx"), os.path.join(md, "voices-v1.0.bin"))
    asr = WhisperModel(V["check_model"], device="cpu", compute_type="int8")
    vocab = asr.hf_tokenizer.get_vocab()
    suppress = [-1] + sorted(i for t, i in vocab.items() if re.search(r"[0-9%$£€]", t))       # numbers must come back as words
    words_json, report, fails, warns = {}, {"lines": []}, [], []
    for ln in plan["lines"]:
        say = ln["say"].replace("|", " "); say = re.sub(r"\s+", " ", say).strip()
        wav = os.path.join(vdir, f"{ln['id']}.wav")
        x, sr = tts.create(say, voice=V["voice"], speed=V["speed"], lang=V["lang"]); sf.write(wav, x, sr)
        from scipy.signal import resample_poly
        a16 = resample_poly(np.asarray(x, np.float64), 16000, sr).astype(np.float32)          # the recogniser takes 16 kHz samples (no audio decoder needed)
        segs, _ = asr.transcribe(a16, language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False, suppress_tokens=suppress)
        hw = [(w.word, w.start, w.end) for s in segs for w in s.words]
        heard = []                                                          # one token per normalised word, with its time
        for w, a, b in hw:
            toks = norm_tokens(w)
            for j, t in enumerate(toks): heard.append((t, a + (b - a) * j / len(toks), a + (b - a) * (j + 1) / len(toks)))
        swords = say.split(); stoks, owner = [], []
        for i, w in enumerate(swords):
            for t in norm_tokens(w): stoks.append(t); owner.append(i)
        sm = difflib.SequenceMatcher(None, stoks, [h[0] for h in heard], autojunk=False)
        tmap, missing = {}, []
        for op, a0, a1, b0, b1 in sm.get_opcodes():
            if op == "equal" or (op == "replace" and a1 - a0 == b1 - b0 and all(same(stoks[a0 + k], heard[b0 + k][0]) for k in range(a1 - a0))):
                for k in range(a1 - a0): tmap[a0 + k] = heard[b0 + k][1:]
            elif op == "replace" and same("".join(stoks[a0:a1]), "".join(h[0] for h in heard[b0:b1])):     # "heatwaves" heard as "heat waves", or the reverse
                t0, t1 = heard[b0][1], heard[b1 - 1][2]
                for k in range(a1 - a0): tmap[a0 + k] = (t0 + (t1 - t0) * k / (a1 - a0), t0 + (t1 - t0) * (k + 1) / (a1 - a0))
            elif op in ("replace", "delete"):
                missing.append(" ".join(stoks[a0:a1]) + (" -> heard '" + " ".join(h[0] for h in heard[b0:b1]) + "'" if b1 > b0 else " -> not heard"))
            elif op == "insert":
                missing.append("extra word heard: '" + " ".join(h[0] for h in heard[b0:b1]) + "'")
        dur = len(x) / sr
        # word times for every script word: matched tokens give times; gaps are filled evenly
        known = sorted(tmap); per_word = []
        for i in range(len(swords)):
            ts = [tmap[k] for k in range(len(stoks)) if owner[k] == i and k in tmap]
            per_word.append([swords[i], ts[0][0], ts[-1][1]] if ts else [swords[i], None, None])
        for i, w in enumerate(per_word):
            if w[1] is None:
                prev = next((per_word[j][2] for j in range(i - 1, -1, -1) if per_word[j][2] is not None), 0.0)
                nxt = next((per_word[j][1] for j in range(i + 1, len(per_word)) if per_word[j][1] is not None), dur)
                w[1], w[2] = prev, max(prev, nxt)
        words_json[ln["id"]] = [[w, round(a, 3), round(b, 3)] for w, a, b in per_word]
        r = {"id": ln["id"], "say": say, "heard": " ".join(h[0] for h in heard), "missing": missing, "speech_start": per_word[0][1], "speech_end": per_word[-1][2], "wav": round(dur, 3), "words": len(swords)}
        report["lines"].append(r)
        if missing: fails.append(f"line {ln['id']}: not recognised as written: {missing}")
        if len(swords) > WD["sentence_max"]: warns.append(f"line {ln['id']}: {len(swords)} words (rule: at most {WD['sentence_max']})")
        print(f"[voice] {ln['id']}: {dur:.2f} s, speech {r['speech_start']:.2f}-{r['speech_end']:.2f}, {'OK' if not missing else 'MISMATCH ' + str(missing)}", flush=True)
    json.dump(words_json, open(os.path.join(vdir, "words.json"), "w"))

    # ---------- layout
    fps = T["fps"]; at = TM["first_at"]; starts = []
    for ln, r in zip(plan["lines"], report["lines"]):
        at += ln.get("pause_before", 0.0) if starts else 0.0
        ln["at"] = round(at, 3); starts.append(at + r["speech_start"]); at = at + r["speech_end"] + TM["line_gap"]
    last = report["lines"][-1]; total = plan["lines"][-1]["at"] + last["speech_end"] + TM["end_tail"]
    N = int(round(total * fps)); total = N / fps
    # ---------- the take (format 3): legs placed on the timeline, joined by dissolves inside camera moves
    line_t = {ln["id"]: (ln["at"] + r["speech_start"], ln["at"] + r["speech_end"]) for ln, r in zip(plan["lines"], report["lines"])}
    take = json.loads(json.dumps(plan["take"])); legs = take["legs"]
    for k, g in enumerate(legs):
        g["t0"] = 0.0 if k == 0 else round(anchor(g.get("from", "start"), line_t, total), 3)
        g["dissolve"] = 0.0 if k == 0 else float(g.get("dissolve", 1.0))
    for k, g in enumerate(legs):
        g["t1"] = total if k == len(legs) - 1 else round(legs[k + 1]["t0"] + legs[k + 1]["dissolve"], 3)
        if g["t1"] - g["t0"] < 1.0: fails.append(f"leg {g['id']}: on screen {g['t1'] - g['t0']:.2f} s (at least 1.0 s)")
        if k and g["t0"] <= legs[k - 1]["t0"] + legs[k - 1]["dissolve"]: fails.append(f"leg {g['id']}: starts before the leg before it has finished dissolving in")
        for key in g["keys"]: key["t"] = round(anchor(key.get("at", "start"), line_t, total), 3)
        for key in g.get("time", []): key["t"] = round(anchor(key.get("at", "start"), line_t, total), 3)
        if g.get("time"):
            tk = sorted(g["time"], key=lambda q: q["t"])
            fw = all(b_["src"] > a_["src"] for a_, b_ in zip(tk, tk[1:])); bw = all(b_["src"] < a_["src"] for a_, b_ in zip(tk, tk[1:]))
            if not (fw or bw): fails.append(f"leg {g['id']}: time keys must move one way through the source (forwards, or backwards for a rise)")
            g["in"] = tk[0]["src"]
        g["keys"] = sorted(g["keys"], key=lambda q: q["t"])
    gr = take.get("graphic")
    if gr:
        ln = gr.get("line", "*")
        if ln == "*":                                                       # the whole take (a date ticker that runs with the data)
            gr["t0"] = round(anchor(gr.get("from", "start"), line_t, total), 3); gr["t1"] = round(anchor(gr.get("to", "end"), line_t, total), 3)
        else:
            assert ln in line_t, f"graphic: line {ln} unknown"
            gr["t0"] = round(anchor(gr.get("from", f"{ln}-0.2"), line_t, total), 3); gr["t1"] = round(anchor(gr.get("to", f"{ln}.end+0.6"), line_t, total), 3)
    cuts = [N]; shots = [{"id": "take", "clip": "take", "from": 0, "frames": N, "dur": round(total, 3), "start": 0.0, "line": plan["lines"][0]["id"], "source": legs[0]["source"]}]
    take["line_t"] = {k: [round(a_, 3), round(b_, 3)] for k, (a_, b_) in line_t.items()}
    # subtitles: phrases and the word each starts on
    for ln in plan["lines"]:
        show = {**plan.get("show", {}), **ln.get("show", {})}
        ph = phrases_of(re.sub(r"\s+", " ", ln["say"]).strip(), WD["phrase_chars"], words_json[ln["id"]], T["gates"]["sub_min"], T["make_video"]["sub_tail"], show)
        counts = [len(p.split()) for p in ph]; ln["split"] = list(np.cumsum(counts)[:-1].astype(int).tolist())
        def disp(p):
            for k, v in show.items(): p = re.sub(re.escape(k), v, p, flags=re.I) if k.lower() in p.lower() else p
            return p
        ln["text"] = [disp(p) for p in ph]
    # ---------- timing checks
    lo, hi = TM["length"]
    if not lo <= total <= hi: fails.append(f"length {total:.2f} s (rule {lo}-{hi} s): {'shorten' if total > hi else 'lengthen'} the script by {abs(total - (hi if total > hi else lo)):.1f} s")
    h0 = plan["lines"][0]["at"] + report["lines"][0]["speech_start"]; h1 = plan["lines"][0]["at"] + report["lines"][0]["speech_end"]
    if h0 > TM["hook_start_by"]: fails.append(f"hook starts at {h0:.2f} s (rule: by {TM['hook_start_by']} s)")
    if h1 > TM["hook_end_by"]: warns.append(f"hook ends at {h1:.2f} s (rule: by {TM['hook_end_by']} s)")
    if report["lines"][0]["words"] > WD["hook_max"]: warns.append(f"hook has {report['lines'][0]['words']} words (rule: at most {WD['hook_max']})")
    pk = [i for i, l in enumerate(plan["lines"]) if l.get("beat") == "peak"]
    if pk:
        u = starts[pk[0]] / total; a, b = TM["peak_window"]
        if not a <= u <= b: warns.append(f"peak starts at {u * 100:.0f}% of the video (rule {a * 100:.0f}-{b * 100:.0f}%)")
    else: warns.append("no line marked beat: peak")
    res = {k: v for k, v in plan.items() if k not in ("shots", "lines")}
    res.update(T["make_video"]); res["grade"] = T["picture"]["grade"]
    prog = T["make_video"]["score"]["prog"]; res["score"] = dict(T["make_video"]["score"], **plan.get("score", {}))
    res["score"]["prog"] = [prog[i % len(prog)] for i in range(len(plan["lines"]))] if "prog" not in plan.get("score", {}) else plan["score"]["prog"]
    res["score_cuts"] = [round(line_t[ln["id"]][0] - TM["cut_lead"], 3) for ln in plan["lines"][1:]]      # one take: the chords change on the lines
    res.update({"cuts": cuts, "shots": shots, "take": take, "lines": plan["lines"], "total": total, "fps": fps})
    json.dump(res, open(resolved_path(out), "w"), indent=1)
    report.update({"total": total, "cuts_s": [round(c / fps, 3) for c in cuts], "fails": fails, "warns": warns})
    json.dump(report, open(os.path.join(out, "voice_report.json"), "w"), indent=1)
    print(f"[voice] length {total:.2f} s, one take of {len(legs)} legs" + "".join(f"; {g['id']} {g['t0']:.2f}-{g['t1']:.2f} s" for g in legs))
    for w in warns: print("[voice] WARN", w)
    for f in fails: print("[voice] FAIL", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
