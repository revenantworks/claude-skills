# Derive the page engine from the export page so the two never drift.
s=open('src.html', encoding='utf-8').read()
a=s.index('const G = /*GEO*/;'); b=s.index('applyTheme(wantTheme());')
e=s[a:b]
def rep(x,y):
    global e
    assert e.count(x)==1, x[:70]
    e=e.replace(x,y)
rep("const VW=1920, VH=1080, BASE=2050, TAU=Math.PI*2;","let VW=1920, VH=1080, KF=1; const BASE=2050, TAU=Math.PI*2;")
rep("proj.rotate([-lon,0]).scale(BASE*z)","proj.rotate([-lon,0]).scale(BASE*z*KF)")
rep("function rhumb(){const cx=VW-190,cy=VH-250;","let RH=null;function rhumb(){const cx=RH?RH[0]:VW-190,cy=RH?RH[1]:VH-250;")
rep("  const hin=clamp(ts/.8);if(si>0&&hin<1&&!SCENES[si-1].card)hud(SCENES[si-1],1,1-hin,si-1,t);hud(s,f,s.card?1:hin,si,t);brandX(c[2],s,f,s.card?0:hin);\n  const fb=Math.max(1-clamp(t/1.2),clamp((t-(TOTAL-1.6))/1.4));if(fb>0){ctx.globalAlpha=fb;ctx.fillStyle='#000';ctx.fillRect(0,0,VW,VH);ctx.globalAlpha=1;}",
"""  if(EXPORT){const hin=clamp(ts/.8);if(si>0&&hin<1&&!SCENES[si-1].card)hud(SCENES[si-1],1,1-hin,si-1,t);hud(s,f,s.card?1:hin,si,t);brandX(c[2],s,f,s.card?0:hin);
  const fb=Math.max(1-clamp(t/1.2),clamp((t-(TOTAL-1.6))/1.4));if(fb>0){ctx.globalAlpha=fb;ctx.fillStyle='#000';ctx.fillRect(0,0,VW,VH);ctx.globalAlpha=1;}}
  else{const z=c[2],ia=clamp((z-1.6)/.8);if(VW>=1300){if(ia<1){ctx.globalAlpha=1-ia;compass(VW-150,VH-235,64);ctx.globalAlpha=1;}drawInset(null,VW-60-260,VH-150-165,260,165,ia);if(!s.card)drawEra(s,f,clamp(ts/.8));}if(s.card)hud(s,f,1,si,t);}""")
rep("function render(t){","let FREE=null;\nfunction render(t){")
rep("c=camAt(si,f);setCam(c);","c=FREE||camAt(si,f);setCam(c);")
open('engine.js','w', encoding='utf-8').write(e)
print('engine ok')
