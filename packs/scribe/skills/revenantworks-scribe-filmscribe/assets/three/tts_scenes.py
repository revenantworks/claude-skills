import json,re,subprocess,soundfile as sf,numpy as np
from kokoro_onnx import Kokoro
k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin')
S=json.load(open('scenes.json'))
TXT=[(r'10⁻⁴³','ten to the minus forty-three'),(r'10⁻³⁶','ten to the minus thirty-six'),(r'10⁻³²','ten to the minus thirty-two'),
 (r'10²⁶','ten to the twenty-six'),(r'2\.725','two point seven two five'),(r'×','times')]
PH=[('dʒˈɔːɹdʒᵻz lˈɛmeɪɾɚ','ʒˈɔːɹʒ ləmˈɛtɹə'),('lˈɛmeɪɾɚ','ləmˈɛtɹə'),('ɡˈʌθ','ɡˈuːθ')]
out={}
for i,s in enumerate(S):
    t=s['narr']
    for a,b in TXT:t=re.sub(a,b,t)
    sents=re.findall(r'[^.!?]+[.!?]+',t) or [t]
    parts=[];caps=[];pos=0.0;sr=24000
    for se in sents:
        ph=k.tokenizer.phonemize(se.strip(),'en-us')
        for a,b in PH:ph=ph.replace(a,b)
        a,sr=k.create(ph,voice='af_heart',speed=0.9,is_phonemes=True)
        gap=np.zeros(int(sr*0.45),dtype=np.float32)
        caps.append([round(pos,2),round(pos+len(a)/sr,2)]);pos+=len(a)/sr+0.45
        parts+= [a,gap]
    y=np.concatenate(parts);fn=f'audio/s{i+1:02d}'
    sf.write(fn+'.wav',y,sr)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',fn+'.wav','-af','loudnorm=I=-16:TP=-1.5','-c:a','libopus','-b:a','40k',fn+'.ogg'],check=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',fn+'.wav','-af','loudnorm=I=-16:TP=-1.5','-c:a','libmp3lame','-b:a','64k',fn+'.mp3'],check=True)
    out[s['id']]={'len':round(len(y)/sr,2),'caps':caps,'n':len(sents)}
    print(s['id'],out[s['id']]['len'],len(sents),flush=True)
json.dump(out,open('audio/timing.json','w'))
