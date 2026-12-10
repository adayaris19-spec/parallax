# One video from its plan (format 3: one continuous take), start to finish: voice and timing, footage, pre-render gates (which
# render the take), assembly, post-render gate.
# usage: python run.py PLAN.json OUT_DIR [--footage DIR] [--goal-dir DIR] [--pre-only]
#   --pre-only stops after the footage sheet (use it before asking for a render).
# A failed pre-render gate stops the run before anything is rendered. Results: OUT_DIR/<id>.mp4, contact_sheet.png,
# footage_sheet.png, voice_report.json, pregate.json, postgate.json, summary.json.
import json, os, subprocess, sys, time
from common import HERE, load_plan, resolved_path

PY = sys.executable


def step(name, *args):
    t = time.time(); print(f"\n=== {name}", flush=True)
    r = subprocess.run([PY, *args], cwd=HERE)
    print(f"=== {name}: {'ok' if r.returncode == 0 else 'FAILED'} in {time.time() - t:.0f} s", flush=True)
    return r.returncode == 0


def main():
    plan_p = os.path.abspath(sys.argv[1]); out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    footage = os.path.abspath(arg("--footage", os.path.join(out, "footage"))); goal_dir = arg("--goal-dir")
    plan = load_plan(plan_p); summary = {"id": plan["id"], "goal": plan.get("goal"), "stages": {}}
    def done(k, ok):
        summary["stages"][k] = ok; json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
        return ok
    v = done("voice", step("voice and timing", "voice.py", plan_p, out))
    if not os.path.exists(resolved_path(out)): sys.exit(1)
    if not done("fetch", step("footage", "fetch.py", plan_p, footage, "--resolved", resolved_path(out))): sys.exit(1)
    pre = done("pregate", step("pre-render gates", "pregate.py", plan_p, out, footage))
    if not (v and pre) or "--pre-only" in sys.argv: sys.exit(0 if (v and pre) else 1)
    # pregate.py already rendered the take (OUT/clips/take.mp4) while measuring it: assembly uses that file
    video = os.path.join(out, f"{plan['id']}.mp4")
    if not done("assemble", step("assembly", os.path.join("..", "shorts-lab", "make_video.py"), resolved_path(out), os.path.join(out, "clips"), os.path.join(out, "voice"), video)): sys.exit(1)
    post = done("postgate", step("post-render gate", "postgate.py", video, out, *(["--goal-dir", goal_dir] if goal_dir else [])))
    sys.exit(0 if post else 1)


if __name__ == "__main__":
    main()
