#!/usr/bin/env bash
# Push / check / fetch the Wan test clip on Kaggle (api.kaggle.com, new-style API token).
# Auth: the session proxy injects the owner's Kaggle token (Authorization: Bearer); nothing is stored here.
# The Kaggle username is learned from the push reply and kept only in a local state file, never in git.
# Usage: ./kaggle_run.sh push | status | fetch <outdir>
set -euo pipefail
API=https://api.kaggle.com/v1/kernels.KernelsApiService
DIR="$(cd "$(dirname "$0")" && pwd)"
STATE="${PX_KAGGLE_STATE:-${TMPDIR:-/tmp}/px-kaggle-ref}"   # holds "user/slug"
call() { curl -sS -X POST -H 'Content-Type: application/json' --data "$2" "$API/$1"; }
ref_json() { python3 -c 'import json,sys;u,s=open(sys.argv[1]).read().strip().split("/");print(json.dumps({"userName":u,"kernelSlug":s}))' "$STATE"; }
case "${1:-}" in
  push)
    body=$(python3 -c 'import json,sys,os
d={"newTitle":"parallax-ai-video-moon-test","text":open(sys.argv[1]).read(),"language":"python","kernelType":"script",
 "isPrivate":True,"enableGpu":True,"enableTpu":False,"enableInternet":True,"machineShape":"NvidiaTeslaT4"}
if os.path.exists(sys.argv[2]): d["slug"]=open(sys.argv[2]).read().strip()
print(json.dumps(d))' "$DIR/wan_clip.py" "$STATE")
    r=$(call SaveKernel "$body"); echo "$r" | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("error") or d.get("url"))'
    echo "$r" | python3 -c 'import json,sys;r=json.load(sys.stdin).get("ref","").strip("/");r=r[5:] if r.startswith("code/") else r;print(r,end="")' > "$STATE.new"
    [ -s "$STATE.new" ] && mv "$STATE.new" "$STATE" || rm -f "$STATE.new";;
  status) call GetKernelSessionStatus "$(ref_json)"; echo;;
  fetch)
    OUT="${2:?outdir}"; mkdir -p "$OUT"; call ListKernelSessionOutput "$(ref_json)" > "$OUT/output.json"
    python3 -I - "$OUT/output.json" "$OUT" <<'PY'
import json,sys,urllib.request,os
d=json.load(open(sys.argv[1])); open(os.path.join(sys.argv[2],"log.txt"),"w").write(d.get("log") or "")
for f in d.get("files",[]):
    n=os.path.basename(f["fileName"]); urllib.request.urlretrieve(f["url"],os.path.join(sys.argv[2],n)); print(n)
PY
    ;;
  *) echo "push | status | fetch <outdir>"; exit 1;;
esac
