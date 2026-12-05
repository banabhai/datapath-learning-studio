import soundfile as sf, json
from kokoro_onnx import Kokoro
k=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
L=["Row height, and column width. Two quick fixes that make any sheet easier to read.",
"When text is cut off, or a number shows as hash signs, the column is too narrow.",
"Select column B. Go to Home, Format, Column Width. Type twenty-eight, and click OK. Now every description fits.",
"For rows, select them, then choose Format, Row Height. Type twenty-four. The rows get more breathing space.",
"Faster still: choose AutoFit Column Width, or double-click the column border. Excel fits the column to the longest entry.",
"Remember: column width counts characters. Row height is measured in points."]
d=[]
for i,t in enumerate(L):
    a,sr=k.create(t,voice="af_heart",speed=0.94,lang="en-us"); sf.write(f"v{i}.wav",a,sr); d.append(len(a)/sr)
print(json.dumps([round(x,2) for x in d]),round(sum(d),1)); json.dump(d,open("dur.json","w"))
