import soundfile as sf, json
from kokoro_onnx import Kokoro
k=Kokoro('kokoro/kokoro-v1.0.onnx','kokoro/voices-v1.0.bin')
L={'desal':('af_heart','en-us',1.05,[
 "What's stopping seawater from growing our food?",
 "Boron. Desalination leaves a little behind, and too much harms crops.",
 "So researchers tried a natural clay from Tunisia.",
 "With the best clay, boron fell by about four fifths, in lab tests.",
 "It beat the other clay, and charcoal ash.",
 "Then they grew lettuce with it.",
 "And the lettuce stayed just as nutritious and healthy."]),
 'malaria':('bm_george','en-gb',1.12,[
 "The test says negative. But the parasite may still be there.",
 "Most rapid tests look for one protein, called H R P 2.",
 "Parasites without it have turned up in Eritrea, Ethiopia, India, and now Bangladesh.",
 "In Bandarban, the country's worst-hit district, researchers confirmed the deletions.",
 "Other tests look for a different protein, L D H. But they're less sensitive.",
 "For now, finding these parasites still mostly takes lab DNA tests."])}
out={}
for s,(v,lang,sp,lines) in L.items():
  out[s]=[]
  for i,t in enumerate(lines):
    a,sr=k.create(t,voice=v,speed=sp,lang=lang); f=f'v5/{s}_{i}.wav'; sf.write(f,a,sr); out[s].append(round(len(a)/sr,2))
print(json.dumps(out))
json.dump(out,open('v5/voicelen.json','w'))
