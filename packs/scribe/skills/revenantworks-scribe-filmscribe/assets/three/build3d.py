import html,json,re,sys
# usage: python3 build3d.py [mark]   (mark: optional text shown top left, e.g. your site name)
MARK=html.escape(sys.argv[1]) if len(sys.argv)>1 else ''
S=json.load(open('scenes.json',encoding='utf-8'));T=json.load(open('audio/timing.json',encoding='utf-8'))
LEAD=1.0;out=[];t=0.0
# One sentence per caption; must split exactly as tts_scenes.py does. St., Mt., Dr. and decimals stay
# inside a sentence, and text after the last full stop is kept, not dropped.
SENT=re.compile(r'(?:St\.|Mt\.|Dr\.|\d\.\d|[^.!?])+(?:[.!?]+|$)')
def split(n):
    return [x.strip() for x in SENT.findall(n) if x.strip()] or [n]
for i,s in enumerate(S):
    tm=T[s['id']];sents=split(s['narr']);assert len(sents)==tm['n'],(s['id'],len(sents),tm['n'])
    caps=[[round(LEAD+a,2),round(LEAD+b,2),x] for (a,b),x in zip(tm['caps'],sents)]
    def at(sub,end=False):
        for c in caps:
            if sub in c[2]:return c[1] if end else c[0]
        raise SystemExit('no '+sub)
    k={};tail=1.8
    if s['id']=='cold':k['bang']=at('began to grow',True)-.15;k['seed']=at('Everything you have');tail=6.0
    if s['id']=='open':tail=2.6
    if s['id']=='next':tail=7.0
    if s['id']=='calendar':k['keys']=[[caps[0][0],0],[caps[2][0],0],[caps[2][1],.03],[caps[3][0],.03],[caps[3][1],.69],[caps[4][0],.69],[caps[4][1],.9945],[caps[5][1],.99998],[caps[6][1],1]];k['zoom']=caps[4][0]
    if s['id']=='question':k['rewind']=at('Run that film');k['leav']=at('Henrietta');k['sli']=at('Vesto');k['lem']=at('In 1927');k['hub']=at('Two years later')
    if s['id']=='evidence':k['b1']=at('Second,');k['b2']=at('Third,');k['s0']=at('First,');k['s1']=at('First,',True)
    if s['id']=='theories':k['name']=at('He called it');k['fail']=at('Then the afterglow');k['abg']=at('Alpha, beta')
    if s['id']=='moments':k['bind']=at('By a millionth');k['soup']=at('At one second');k['nuc']=at('And by three')
    if s['id']=='inflation':k['boom']=LEAD+1.2
    if s['id']=='matter':k['ann']=at('Then came the great')+.4;k['you']=at('You exist')
    if s['id']=='forge':k['fuse']=at('As the universe cooled')+1.5;k['stop']=at('Then it grew');k['mix']=at('What it made')
    if s['id']=='fog':k['lift']=at('Then, everywhere')+.6
    dur=round(LEAD+tm['len']+tail,2)
    d={x:s[x] for x in('id','title','date','hud','card') if s.get(x)}
    d.update(t0=round(t,2),dur=dur,len=tm['len'],caps=caps,k=k,file=f'audio/s{i+1:02d}.mp3');out.append(d);t+=dur
tpl=open('page.html',encoding='utf-8').read()
js=open('film.js',encoding='utf-8').read().replace('__SCENES__',json.dumps(out,ensure_ascii=False).replace('</','<\\/'))
html=tpl.replace('/*__FILM__*/',js).replace('__MARK__',MARK).replace('__TOTAL__',f"{int(t)//60}:{int(t)%60:02d}")
assert '__' not in html.replace('__doc','').replace('__proto__',''),[m for m in re.findall(r'__\w+__',html)]
open('film3d.html','w',encoding='utf-8',newline='\n').write(html);print('total',round(t,1),'s',len(html),'bytes')
