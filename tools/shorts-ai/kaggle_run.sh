#!/usr/bin/env bash
# Push / check / fetch the Wan test clip on Kaggle through the legacy REST API.
# Auth: the session proxy injects the owner's Kaggle key for www.kaggle.com (nothing stored here).
# Usage: KAGGLE_USER=<kaggle username> ./kaggle_run.sh push|status|fetch [outdir]
set -euo pipefail
U="${KAGGLE_USER:?set KAGGLE_USER to the Kaggle username}"; SLUG="parallax-ai-video-test"
API=https://www.kaggle.com/api/v1; DIR="$(cd "$(dirname "$0")" && pwd)"
case "${1:-}" in
  push)
    python3 - "$DIR/wan_clip.py" "$U/$SLUG" > /tmp/kpush.json <<'PY'
import json,sys
print(json.dumps({"slug":sys.argv[2],"newTitle":"parallax-ai-video-test","text":open(sys.argv[1]).read(),
 "language":"python","kernelType":"script","isPrivate":True,"enableGpu":True,"enableTpu":False,
 "enableInternet":True,"datasetDataSources":[],"competitionDataSources":[],"kernelDataSources":[],
 "modelDataSources":[],"categoryIds":[],"machineShape":"NvidiaTeslaT4"}))
PY
    curl -sS -X POST -H 'Content-Type: application/json' --data @/tmp/kpush.json "$API/kernels/push"; echo;;
  status) curl -sS "$API/kernels/status?userName=$U&kernelSlug=$SLUG"; echo;;
  fetch)
    OUT="${2:?outdir}"; mkdir -p "$OUT"
    curl -sS "$API/kernels/output?userName=$U&kernelSlug=$SLUG" > "$OUT/output.json"
    python3 -I - "$OUT/output.json" "$OUT" <<'PY'
import json,sys,urllib.request,os
d=json.load(open(sys.argv[1]))
open(os.path.join(sys.argv[2],"log.txt"),"w").write(d.get("log") or "")
for f in d.get("files",[]):
    n=os.path.basename(f["fileName"]); urllib.request.urlretrieve(f["url"], os.path.join(sys.argv[2],n)); print(n)
PY
    ;;
  *) echo "push|status|fetch"; exit 1;;
esac
