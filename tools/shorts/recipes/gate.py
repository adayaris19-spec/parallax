# Gates for our own changes to a plate (HANDBOOK.md section 5): never pitch black after the change; no flicker in added light.
# ("Nothing appearing before its cause" is built into the recipes themselves: the heat map shows a reef only from the date NOAA
# measured it; lamps are switched by their cause.) Reads OUT/recipes.json written by shots.py; writes OUT/recipes_gate.json.
# usage: python -m recipes.gate OUT      exit 1 on a FAIL
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load_template

def main():
    out = sys.argv[1]; G = load_template()["gates"]; p = os.path.join(out, "recipes.json")
    rows = json.load(open(p)) if os.path.exists(p) else []; res = {}
    for r in rows: res.setdefault(r["shot"], []).append(r)
    rep = {}; ok = True
    for sid, rs in res.items():
        rs.sort(key=lambda r: r["i"]); f, w = [], []
        bl = max(r["black"] for r in rs)
        if bl > G["black_fail"]: f.append(f"{bl * 100:.0f}% pitch black after the light recipe")
        add = [r["added"] for r in rs]
        for a, b in zip(add, add[1:]):                          # samples a quarter second apart
            if abs(b - a) > max(3.0, 0.35 * max(abs(a), abs(b))): w.append(f"added light jumps {a:.1f} -> {b:.1f} levels in 0.25 s"); break
        rep[sid] = {"black_max": round(bl, 3), "added_mean": round(sum(add) / len(add), 2), "fails": f, "warns": w}; ok &= not f
    json.dump(rep, open(os.path.join(out, "recipes_gate.json"), "w"), indent=1)
    for k, v in rep.items(): print(f"[recipes] {k}: black {v['black_max']:.3f}, added {v['added_mean']} {'FAIL ' + '; '.join(v['fails']) if v['fails'] else 'ok'} {'; '.join(v['warns'])}")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
