"""Voice every scene of scenes.json; write audio/sNN.mp3 and audio/timing.json for build3d.py, and phonemes.txt
(how each sentence was said).

Run it in the episode folder, with the two model files beside it. Example: python tts_scenes.py
"""
import json,os,re,shutil,subprocess,sys
if {'-h','--help'}&set(sys.argv[1:]):print(__doc__);sys.exit(0)
for f in('scenes.json','kokoro-v1.0.onnx','voices-v1.0.bin'):
    if not os.path.exists(f):sys.exit(f'tts_scenes: {f} is missing here'+('; it is in the kokoro-onnx release model-files-v1.0 on GitHub' if 'v1.0' in f else ''))
try:
    import soundfile as sf,numpy as np
    from kokoro_onnx import Kokoro
except ImportError as e:sys.exit(f'tts_scenes: {e}. Run pip install kokoro-onnx==0.6.1 soundfile==0.14.0')
if not shutil.which('ffmpeg'):sys.exit('tts_scenes: ffmpeg is not on the PATH. Install it first.')
os.makedirs('audio',exist_ok=True)
k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin')
# Voice: af_heart (clear) blended with af_bella (warmer), a touch slower, sentence gaps that follow the
# punctuation, 12 ms fades so nothing clicks, then a gentle de-ess and compression for a smooth read.
V=k.get_voice_style('af_heart')*.7+k.get_voice_style('af_bella')*.3
AF='highpass=f=70,deesser=i=0.35,acompressor=threshold=0.18:ratio=2:attack=15:release=180,loudnorm=I=-16:TP=-1.5'
S=json.load(open('scenes.json',encoding='utf-8'))
TXT=[(r'10⁻⁴³','ten to the minus forty-three'),(r'10⁻³⁶','ten to the minus thirty-six'),(r'10⁻³²','ten to the minus thirty-two'),
 (r'10²⁶','ten to the twenty-six'),(r'2\.725','two point seven two five'),(r'×','times')]
PH=[('dʒˈɔːɹdʒᵻz lˈɛmeɪɾɚ','ʒˈɔːɹʒ ləmˈɛtɹə'),('lˈɛmeɪɾɚ','ləmˈɛtɹə'),('ɡˈʌθ','ɡˈuːθ')]
def tighten(a,sr,lo=0.2,keep=0.15,frac=0.3,thr=0.012):
    # Kokoro holds a comma as long as a full stop; each pause of lo s or more inside a sentence becomes
    # keep+frac*(d-keep) (0.44 s to 0.24 s), cut from its middle with a 5 ms crossfade. scripts/tts.py has the same.
    n=int(sr*.01);m=len(a)//n
    if m<3:return a
    q=np.abs(a[:m*n]).reshape(m,n).max(1)<thr;out,last,i,xf=[],0,0,int(sr*.005)
    while i<m:
        if not q[i]:i+=1;continue
        j=i
        while j<m and q[j]:j+=1
        d=(j-i)*n/sr
        if d>=lo and i>0 and j<m:
            cut=int((d-(keep+frac*(d-keep)))*sr);s0=(i*n+j*n)//2-cut//2;s1=s0+cut
            seg=a[last:s0+xf].copy();w=np.linspace(1,0,xf,dtype=np.float32)
            seg[-xf:]=seg[-xf:]*w+a[s1:s1+xf]*(1-w);out.append(seg);last=s1+xf
        i=j
    out.append(a[last:]);return np.concatenate(out)
SENT=re.compile(r'(?:St\.|Mt\.|Dr\.|\d\.\d|[^.!?])+(?:[.!?]+|$)')  # the same split as build3d.py
out={};said=[]
for i,s in enumerate(S):
    t=s['narr']
    for a,b in TXT:t=re.sub(a,b,t)
    sents=[x for x in SENT.findall(t) if x.strip()] or [t]
    parts=[];caps=[];pos=0.0;sr=24000
    for se in sents:
        ph=k.tokenizer.phonemize(se.strip(),'en-us')
        for a,b in PH:ph=ph.replace(a,b)
        said.append(f"{s['id']} | {se.strip()} | {ph}")
        a,sr=k.create(ph,voice=V,speed=0.92,is_phonemes=True)
        a=tighten(np.asarray(a,dtype=np.float32),sr)
        fd=int(sr*.012);a=a.copy();a[:fd]*=np.linspace(0,1,fd);a[-fd:]*=np.linspace(1,0,fd)
        g=0.55 if se.strip().endswith('?') else 0.3 if len(se.split())<5 else 0.4
        gap=np.zeros(int(sr*g),dtype=np.float32)
        caps.append([round(pos,2),round(pos+len(a)/sr,2)]);pos+=len(a)/sr+g
        parts+= [a,gap]
    y=np.concatenate(parts);fn=f'audio/s{i+1:02d}'
    sf.write(fn+'.wav',y,sr)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',fn+'.wav','-af',AF,'-c:a','libopus','-b:a','40k',fn+'.ogg'],check=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',fn+'.wav','-af',AF,'-c:a','libmp3lame','-b:a','64k',fn+'.mp3'],check=True)
    out[s['id']]={'len':round(len(y)/sr,2),'caps':caps,'n':len(sents)}
    print(s['id'],out[s['id']]['len'],len(sents),flush=True)
json.dump(out,open('audio/timing.json','w',encoding='utf-8'))
open('phonemes.txt','w',encoding='utf-8').write('\n'.join(said)+'\n')
