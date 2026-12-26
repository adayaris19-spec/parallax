import json, os, sys, urllib.request, soundfile as sf
from kokoro_onnx import Kokoro
d=os.path.expanduser("~/.cache/kokoro"); os.makedirs(d,exist_ok=True)
U="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
for f in ("kokoro-v1.0.onnx","voices-v1.0.bin"):
    p=os.path.join(d,f)
    if not os.path.exists(p): urllib.request.urlretrieve(U+f,p+".part"); os.replace(p+".part",p)
tts=Kokoro(os.path.join(d,"kokoro-v1.0.onnx"),os.path.join(d,"voices-v1.0.bin"))
L=json.load(open(sys.argv[1])); out=sys.argv[2]
for g,lines in L.items():
    for i,s in lines:
        x,sr=tts.create(s,voice="am_michael",speed=1.12,lang="en-us"); sf.write(f"{out}/{i}.wav",x,sr); print(i, round(len(x)/sr,2))
