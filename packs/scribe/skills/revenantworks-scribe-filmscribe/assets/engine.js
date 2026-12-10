const G = /*GEO*/;
/*SCENES*/
let VW=1920, VH=1080, KF=1; const BASE=2050, TAU=Math.PI*2;
// Neutral chart palette. To brand a film, swap these two objects for a brand's tokens (brandscribe keeps brands).
const THEMES={
 light:{COL:{SP:'#9A5B12',FR:'#1F5FB8',EN:'#A8324A',NO:'#1E7A70',NT:'#5E5444',DU:'#6A55B8',MIG:'#5E5444',ICE:'#1F6F86',SEA:'#1F6F86',INK:'#2A2118'},
  ocean:'#D3DED8',land:'#F6F0E2',ripple:['#C9D6CF','#D3DED8','#C5D2CB','#D3DED8','#BFCDC6'],grat:'rgba(120,90,30,.18)',rhumb:'rgba(90,80,60,.1)',coast:'rgba(42,33,24,',
  river:'#A3C6C2',states:'rgba(100,92,80,',text:'#2A2118',sub:'#665E52',halo:'rgba(246,240,226,.94)',dark:'rgba(42,33,24,.9)',acc:'#8A5A12',gold:'#C9A04A',
  ice:'rgba(222,238,242,.92)',iceEdge:'#1F6F86',landZone:'#E9DFC8',panel:'rgba(252,249,242,.94)',panelEdge:'#D6D0C4',card:'rgba(246,240,226,.88)',vig:'rgba(120,90,30,.24)',
  tree:['#7d8a5a','#98a670'],riv2:['#93BDB9','#C3E0DD'],mount:['#EFE3C9','#D6C39C'],storm:'rgba(31,111,134,.65)',grainA:20},
 dark:{COL:{SP:'#F0A866',FR:'#93BEF5',EN:'#EFA0B4',NO:'#6CCABF',NT:'#C9BCA2',DU:'#B9B0F4',MIG:'#C9BCA2',ICE:'#8FE6EA',SEA:'#5CC3DD',INK:'#ECE6DA'},
  ocean:'#1B2226',land:'#302A21',ripple:['#1F272B','#1B2226','#222B30','#1B2226','#263035'],grat:'rgba(201,160,74,.13)',rhumb:'rgba(201,160,74,.07)',coast:'rgba(236,230,218,',
  river:'#1f4a4a',states:'rgba(190,182,168,',text:'#ECE6DA',sub:'#BDB5A6',halo:'rgba(27,34,38,.92)',dark:'rgba(12,14,16,.92)',acc:'#D9A84E',gold:'#D9A84E',
  ice:'rgba(236,230,218,.3)',iceEdge:'#8FE6EA',landZone:'#3E372B',panel:'rgba(40,36,30,.92)',panelEdge:'#4A453C',card:'rgba(27,34,38,.86)',vig:'rgba(0,0,0,.55)',
  tree:['#3e4a2c','#55633c'],riv2:['#1f4a4a','#2f6b6a'],mount:['#43392A','#2A2419'],storm:'rgba(143,230,234,.55)',grainA:16}};
let TH=THEMES.light, COL=TH.COL, THEME='light', grain=null, vg=null;
const NAME={MIG:'First peoples',ICE:'Ice sheets',NT:'Native nations',NO:'Norse',SP:'Spain',EN:'England',FR:'France',DU:'Dutch Republic'};
let OCEAN, LANDC, BONE, ACC, DARK, HALO; const PAPER='#F5F0E3';
const EXPORT = location.hash.startsWith('#export');
function wantTheme(){if(EXPORT)return location.hash==='#exportdark'?'dark':'light';const a=document.documentElement.dataset.theme;if(a==='dark'||a==='light')return a;return matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}
const DISP='Oswald', MONO='IBM Plex Mono';
function applyTheme(name){THEME=name;TH=THEMES[name];COL=TH.COL;OCEAN=TH.ocean;LANDC=TH.land;BONE=TH.text;ACC=TH.acc;DARK=TH.dark;HALO=TH.halo;grain=null;vg=null;for(const k in pats)delete pats[k];}

// ---- timeline ----
let T=0, n=0;
const VO=/*VOICE*/;
SCENES.forEach((s,i)=>{s.dur=VO[i].dur; s.t0=T; T+=s.dur; if(!s.card) s.n=++n;});
const TOTAL=T;
SCENES.forEach((s,i)=>{const S=VO[i].sent;s.caps=S.map((x,j)=>({t0:s.t0+1+x[0],t1:s.t0+1+(j<S.length-1?S[j+1][0]:x[1]+.6),txt:x[2]}));});

// ---- helpers ----
const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x;
const ease=u=>u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;
const eout=u=>1-Math.pow(1-u,3);
const back=u=>{const c=1.7;return 1+(c+1)*Math.pow(u-1,3)+c*Math.pow(u-1,2);};
function rng(seed){return()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
function chaikin(p,k){for(let j=0;j<k;j++){const o=[p[0]];for(let i=0;i<p.length-1;i++){const a=p[i],b=p[i+1];o.push([a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25],[a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75]);}o.push(p[p.length-1]);p=o;}return p;}

// ---- canvas ----
const cv=document.getElementById('cv'), ctx=cv.getContext('2d');
const proj=d3.geoConicConformal().parallels([25,55]).precision(0.4);
const path=d3.geoPath(proj,ctx);
// ---- land at five levels of detail, with a box per polygon: a frame projects only what it can show, no finer than a pixel ----
function dpRing(r,tol){if(r.length<5)return r;const keep=new Uint8Array(r.length);keep[0]=keep[r.length-1]=1;const st=[[0,r.length-1]],t2=tol*tol;
  while(st.length){const[a,b]=st.pop();const A=r[a],B=r[b],k=Math.cos((A[1]+B[1])*Math.PI/360),ax=A[0]*k,bx=B[0]*k,dx=bx-ax,dy=B[1]-A[1],L=dx*dx+dy*dy;let m=-1,md=t2;
    for(let i=a+1;i<b;i++){const px=r[i][0]*k-ax,py=r[i][1]-A[1];let d;if(!L)d=px*px+py*py;else{const u=Math.max(0,Math.min(1,(px*dx+py*dy)/L)),qx=px-u*dx,qy=py-u*dy;d=qx*qx+qy*qy;}if(d>md){md=d;m=i;}}
    if(m>0){keep[m]=1;st.push([a,m],[m,b]);}}
  return r.filter((_,i)=>keep[i]);}
function lonArc(ls){const v=[...new Set(ls.map(x=>((x%360)+540)%360-180))].sort((a,b)=>a-b);if(v.length<2)return[v[0]||0,v[0]||0];let g=v[0]+360-v[v.length-1],at=0;
  for(let i=1;i<v.length;i++)if(v[i]-v[i-1]>g){g=v[i]-v[i-1];at=i;}return at?[v[at],v[at-1]+360]:[v[0],v[v.length-1]];}
const LTOL=[0,.02,.05,.12,.3],LPOLY=G.land.map(poly=>{const ls=[],la=[];for(const p of poly[0]){ls.push(p[0]);la.push(p[1]);}
  return{lon:lonArc(ls),lat:[Math.min(...la),Math.max(...la)],lod:LTOL.map(tol=>tol?poly.map(r=>dpRing(r,tol)).filter(r=>r.length>=4):poly)};});
const LANDL=LTOL.map((_,i)=>({type:'MultiPolygon',coordinates:LPOLY.map(p=>p.lod[i]).filter(p=>p.length)}));
function lodFor(px){const up=proj.scale()*Math.PI/180*(cv.width/VW);let i=0;for(let k=1;k<LTOL.length;k++)if(LTOL[k]*up<=px)i=k;return i;}
function viewBox(){const ls=[],la=[],c=proj.invert([VW/2,VH/2]);if(!c||!isFinite(c[0]))return null;
  for(let i=0;i<=12;i++)for(const q of [[VW*i/12,-60],[VW*i/12,VH+60],[-60,VH*i/12],[VW+60,VH*i/12]]){const g=proj.invert(q);if(!g||!isFinite(g[0])||!isFinite(g[1]))return null;ls.push(c[0]+(((g[0]-c[0])%360)+540)%360-180);la.push(g[1]);}
  const np=proj([0,89.9]),sp=proj([0,-89.9]);let lat=[Math.min(...la)-2,Math.max(...la)+2];if(np&&np[0]>-60&&np[0]<VW+60&&np[1]>-60&&np[1]<VH+60)return{lon:null,lat:[lat[0],90]};if(sp&&sp[0]>-60&&sp[0]<VW+60&&sp[1]>-60&&sp[1]<VH+60)return{lon:null,lat:[-90,lat[1]]};
  return{lon:[Math.min(...ls)-2,Math.max(...ls)+2],lat};}
function arcsMeet(a,b){if(b[1]-b[0]>=360||a[1]-a[0]>=360)return true;for(const s of [-360,0,360])if(a[0]+s<=b[1]&&a[1]+s>=b[0])return true;return false;}
function landFor(px){const i=lodFor(px),vb=viewBox();if(!vb)return LANDL[i];return{type:'MultiPolygon',coordinates:LPOLY.filter(p=>p.lat[1]>=vb.lat[0]&&p.lat[0]<=vb.lat[1]&&(!vb.lon||arcsMeet(p.lon,vb.lon))).map(p=>p.lod[i]).filter(p=>p.length)};}
const LAND={type:'MultiPolygon',coordinates:G.land}, LAKES={type:'MultiPolygon',coordinates:G.lakes}, RIV={type:'MultiPolygon',coordinates:G.rivers};
const STATES={type:'MultiLineString',coordinates:G.states}, GRAT=d3.geoGraticule().step([10,10]).precision(1)();
const dense=r=>r.flatMap((a,i)=>{if(i===r.length-1)return[a];const b=r[i+1],n=Math.max(1,Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/.25));return Array.from({length:n},(_,k)=>[a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n]);});
const HI=G.hi.map(h=>{const [x0,y0,x1,y1]=h.box;let ring=dense([[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]]);let b={type:'Polygon',coordinates:[ring]};if(d3.geoArea(b)>2*Math.PI)b={type:'Polygon',coordinates:[ring.slice().reverse()]};const q=.04,ri=dense([[x0+q,y0+q],[x1-q,y0+q],[x1-q,y1-q],[x0+q,y1-q],[x0+q,y0+q]]);let bi={type:'Polygon',coordinates:[ri]};if(d3.geoArea(bi)>2*Math.PI)bi={type:'Polygon',coordinates:[ri.slice().reverse()]};return{box:h.box,rect:b,inner:bi,land:{type:'MultiPolygon',coordinates:h.land}};});
const pats={};
function hatch(c){if(pats[c])return pats[c];const p=document.createElement('canvas');p.width=p.height=18;const g=p.getContext('2d');g.strokeStyle=c;g.globalAlpha=.45;g.lineWidth=2.2;g.beginPath();for(let i=-18;i<36;i+=9){g.moveTo(i,18);g.lineTo(i+18,0);}g.stroke();return pats[c]=ctx.createPattern(p,'repeat');}

function makeGrain(){const p=document.createElement('canvas');p.width=p.height=256;const g=p.getContext('2d');const d=g.createImageData(256,256),r=rng(7);for(let i=0;i<d.data.length;i+=4){const v=r()*255;d.data[i]=v;d.data[i+1]=v*.9;d.data[i+2]=v*.7;d.data[i+3]=TH.grainA;}g.putImageData(d,0,0);grain=ctx.createPattern(p,'repeat');}

// ---- camera ----
function camAt(si,f){
  const s=SCENES[si];let K=s.cam;
  if(K[0][0]>0&&si>0){const pk=SCENES[si-1].cam;K=[[0,...pk[pk.length-1].slice(1)],...K];}
  if(f<=K[0][0])return K[0].slice(1);
  for(let k=0;k<K.length-1;k++){const A=K[k],B=K[k+1];if(f<=B[0]){
    const u=ease((f-A[0])/(B[0]-A[0])),r=B[3]/A[3];
    const up=r>3?1-Math.pow(1-u,2.2):r<1/3?Math.pow(u,2.2):u;
    return[A[1]+(B[1]-A[1])*up,A[2]+(B[2]-A[2])*up,Math.exp(Math.log(A[3])+(Math.log(B[3])-Math.log(A[3]))*u)];}}
  return K[K.length-1].slice(1);
}
function setCam([lon,lat,z]){proj.rotate([-lon,0]).scale(BASE*z*KF).translate([0,0]).clipExtent(null);const p=proj([lon,lat]);proj.translate([VW/2-p[0],VH/2-p[1]]).clipExtent([[-60,-60],[VW+60,VH+60]]);projB.rotate(proj.rotate()).scale(proj.scale()).translate(proj.translate()).clipExtent(proj.clipExtent());}

// ---- base map ----
// paths go straight into Path2D through a twin projection with no resampling (the data is dense enough), and are kept while the camera holds
const projB=d3.geoConicConformal().parallels([25,55]).precision(0);
const PB={p:null,moveTo(x,y){this.p.moveTo(x,y);},lineTo(x,y){this.p.lineTo(x,y);},closePath(){this.p.closePath();},arc(x,y,r){this.p.moveTo(x+r,y);this.p.arc(x,y,r,0,TAU);}},pctx=d3.geoPath(projB,PB);
function P2(g){PB.p=new Path2D();pctx(g);const p=PB.p;PB.p=null;return p;}
let MAPK='',MAPP=null;
function mapPaths(){const k=proj.rotate()[0]+','+proj.scale()+','+proj.translate()+','+cv.width+','+VW;if(k===MAPK&&MAPP)return MAPP;MAPK=k;
  return MAPP={grat:P2(GRAT),land:P2(landFor(1)),rip:P2(landFor(3)),lakes:P2(LAKES),riv:P2(RIV),states:P2(STATES)};}
function drawMap(z){
  ctx.fillStyle=OCEAN;ctx.fillRect(0,0,VW,VH);
  const M=mapPaths();ctx.strokeStyle=TH.grat;ctx.lineWidth=1;ctx.setLineDash([6,6]);ctx.stroke(M.grat);ctx.setLineDash([]);rhumb();
  const land=M.land;
  const W=[34,27,20,13,6];for(let i=0;i<5;i++){ctx.lineWidth=W[i];ctx.strokeStyle=TH.ripple[i];ctx.stroke(M.rip);}
  ctx.fillStyle=LANDC;ctx.fill(land);
  const ha=clamp((z-3.5)/1.5);const hiP=[];
  if(ha>0)for(const h of HI){const hl=P2(h.land);hiP.push([h,hl]);ctx.globalAlpha=ha;ctx.fillStyle=OCEAN;ctx.fill(P2(h.rect));ctx.fillStyle=LANDC;ctx.fill(hl);ctx.globalAlpha=1;}
  const lakes=M.lakes;ctx.fillStyle=OCEAN;ctx.fill(lakes);ctx.strokeStyle=TH.coast+'.4)';ctx.lineWidth=1;ctx.stroke(lakes);
  const ra=clamp((6-z)/3);if(ra>0){ctx.globalAlpha=ra;ctx.fillStyle=TH.river;ctx.fill(M.riv);ctx.globalAlpha=1;}
  const sa=clamp((7-z)/3);if(sa>0){ctx.strokeStyle=TH.states+(.3*sa)+')';ctx.lineWidth=1;ctx.stroke(M.states);}
  ctx.strokeStyle=TH.coast+(.75*(1-ha))+')';ctx.lineWidth=1.5;ctx.stroke(land);
  for(const[h,hl]of hiP){ctx.save();ctx.clip(P2(h.inner));ctx.strokeStyle=TH.coast+(.75*ha)+')';ctx.lineWidth=1.5;ctx.stroke(hl);ctx.restore();}
}
let RH=null;function rhumb(){const cx=RH?RH[0]:VW-190,cy=RH?RH[1]:VH-250;ctx.save();ctx.strokeStyle=TH.rhumb;ctx.lineWidth=1;ctx.beginPath();for(let i=0;i<32;i++){const a=i*TAU/32;ctx.moveTo(cx,cy);ctx.lineTo(cx+Math.cos(a)*2600,cy+Math.sin(a)*2600);}ctx.stroke();ctx.restore();}
function compass(cx,cy,r){ctx.save();ctx.translate(cx,cy);ctx.globalAlpha=.9;ctx.strokeStyle=BONE;ctx.lineWidth=1.3;
  ctx.beginPath();ctx.arc(0,0,r,0,TAU);ctx.stroke();ctx.beginPath();ctx.arc(0,0,r*.86,0,TAU);ctx.stroke();
  for(let i=0;i<32;i++){const a=i*TAU/32,l=i%4?6:12;ctx.beginPath();ctx.moveTo(Math.cos(a)*r*.86,Math.sin(a)*r*.86);ctx.lineTo(Math.cos(a)*(r*.86-l),Math.sin(a)*(r*.86-l));ctx.stroke();}
  for(let i=7;i>=0;i--){const a=i*TAU/8-Math.PI/2,L=i%2?r*.5:r*.82,w=i%2?6:10;for(const sd of[-1,1]){ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(Math.cos(a)*L,Math.sin(a)*L);ctx.lineTo(Math.cos(a+sd*Math.PI/2)*w,Math.sin(a+sd*Math.PI/2)*w);ctx.closePath();ctx.fillStyle=sd<0?TH.gold:(THEME==='dark'?'#906900':'#FEFBF5');ctx.fill();ctx.strokeStyle=THEME==='dark'?'#261A01':'#906900';ctx.stroke();}}
  ctx.font=`700 26px ${DISP}`;ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle=ACC;ctx.fillText('N',0,-r-18);ctx.restore();}
// ---- text ----
function txt(s,x,y,o){ctx.font=o.f;ctx.letterSpacing=(o.ls||0)+'px';ctx.textAlign=o.al||'left';ctx.textBaseline=o.bl||'middle';ctx.lineJoin='round';
  if(o.halo!==false){ctx.strokeStyle=HALO;ctx.lineWidth=o.hw||7;ctx.strokeText(s,x,y);}ctx.fillStyle=o.c;ctx.fillText(s,x,y);ctx.letterSpacing='0px';}

// ---- items ----
function alphaOf(it,f,d){let a=clamp((f-it.a)*d/.6);if(it.e!=null)a*=1-clamp((f-it.e)*d/.8);return a;}
const curve=d3.line().curve(d3.curveCatmullRomClosed.alpha(.5)).context(ctx);
const curveOpen=d3.line().curve(d3.curveCatmullRom.alpha(.5)).context(ctx);

function drZone(it,al,f,d){
  const P=it.pts.map(p=>proj(p)),c=COL[it.c];ctx.save();ctx.globalAlpha=al;
  const g=clamp((f-it.a)*d/2.2);
  if(g<1){const o=proj(it.grow||d3.geoCentroid({type:'MultiPoint',coordinates:it.pts}));let R=0;for(const p of P)R=Math.max(R,Math.hypot(p[0]-o[0],p[1]-o[1]));ctx.beginPath();ctx.arc(o[0],o[1],Math.max(1,R*1.08*eout(g)),0,TAU);ctx.clip();}
  ctx.beginPath();curve(P);
  if(it.style==='ice'){ctx.fillStyle=TH.ice;ctx.fill();ctx.strokeStyle=TH.iceEdge;ctx.lineWidth=2;ctx.stroke();}
  else if(it.style==='land'){ctx.fillStyle=TH.landZone;ctx.fill();ctx.fillStyle=hatch(c);ctx.fill();ctx.strokeStyle=c;ctx.lineWidth=2.5;ctx.setLineDash([10,7]);ctx.stroke();}
  else{ctx.fillStyle=c;ctx.globalAlpha=al*.2;ctx.fill();ctx.globalAlpha=al;ctx.fillStyle=hatch(c);ctx.fill();ctx.strokeStyle=c;ctx.lineWidth=3;ctx.setLineDash([12,8]);ctx.stroke();}
  ctx.restore();
  if(it.label){const la=al*clamp((f-it.a)*d/1.4-.4);if(la>0){const p=proj(it.at),fnt=`700 ${(it.s||28)+4}px ${DISP}`,w=tw(it.label,fnt,it.ls||4);qlab(2,[{r:[p[0]-w/2,p[1]-18,p[0]+w/2,p[1]+18],draw:()=>{ctx.globalAlpha=la;txt(it.label,p[0],p[1],{f:fnt,ls:it.ls||4,al:'center',c});}}]);}}
}
function llPts(it){if(it._ll)return it._ll;let p=it.pts.map(q=>q.slice());for(let i=1;i<p.length;i++){while(p[i][0]-p[i-1][0]>180)p[i][0]-=360;while(p[i][0]-p[i-1][0]<-180)p[i][0]+=360;}if(it.kind==='land')p=chaikin(p,2);const o=[p[0]];
  for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],k=Math.max(1,Math.ceil(d3.geoDistance(a,b)*180/Math.PI/1.2)),ip=d3.geoInterpolate(a,b);for(let j=1;j<=k;j++)o.push(ip(j/k));}
  return it._ll=o;}
function partial(P,p){const L=[0];for(let i=1;i<P.length;i++)L.push(L[i-1]+Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]));const tg=L[L.length-1]*p,o=[P[0]];
  for(let i=1;i<P.length;i++){if(L[i]<=tg)o.push(P[i]);else{const u=(tg-L[i-1])/(L[i]-L[i-1]||1);o.push([P[i-1][0]+(P[i][0]-P[i-1][0])*u,P[i-1][1]+(P[i][1]-P[i-1][1])*u]);break;}}return o;}
function poly(o){ctx.beginPath();ctx.moveTo(o[0][0],o[0][1]);for(let i=1;i<o.length;i++)ctx.lineTo(o[i][0],o[i][1]);}
function heading(o){const n=o.length;if(n<2)return 0;let j=n-2;while(j>0&&Math.hypot(o[n-1][0]-o[j][0],o[n-1][1]-o[j][1])<6)j--;return Math.atan2(o[n-1][1]-o[j][1],o[n-1][0]-o[j][0]);}
function ship(x,y,dir,c,raft){ctx.save();ctx.translate(x,y-4);ctx.scale(Math.cos(dir)<0?-1.25:1.25,1.25);ctx.lineJoin='round';
  ctx.fillStyle=DARK;ctx.beginPath();ctx.ellipse(0,6,20,5,0,0,TAU);ctx.fill();
  if(raft){ctx.fillStyle='#8a6a45';ctx.fillRect(-14,-2,28,7);ctx.strokeStyle=DARK;ctx.lineWidth=2;ctx.strokeRect(-14,-2,28,7);ctx.beginPath();ctx.moveTo(0,-2);ctx.lineTo(0,-22);ctx.stroke();ctx.fillStyle=PAPER;ctx.beginPath();ctx.moveTo(1,-21);ctx.lineTo(12,-12);ctx.lineTo(1,-5);ctx.fill();ctx.restore();return;}
  ctx.fillStyle='#5a3d22';ctx.strokeStyle=DARK;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(-18,-4);ctx.lineTo(18,-6);ctx.quadraticCurveTo(12,6,-12,5);ctx.closePath();ctx.fill();ctx.stroke();
  ctx.beginPath();ctx.moveTo(-2,-5);ctx.lineTo(-2,-32);ctx.moveTo(9,-6);ctx.lineTo(9,-24);ctx.stroke();
  ctx.fillStyle=PAPER;ctx.beginPath();ctx.moveTo(-11,-29);ctx.quadraticCurveTo(-1,-20,-11,-9);ctx.lineTo(7,-9);ctx.quadraticCurveTo(10,-20,7,-29);ctx.closePath();ctx.fill();ctx.stroke();
  ctx.fillStyle=c;ctx.fillRect(-5,-24,4,10);ctx.fillRect(-9,-21,12,4);
  ctx.beginPath();ctx.moveTo(-2,-32);ctx.lineTo(8,-35);ctx.lineTo(-2,-38);ctx.fill();ctx.restore();}
function drRoute(it,al,f,d){
  const c=COL[it.c],P=llPts(it).map(p=>proj(p)),p=ease(clamp((f-it.a)/(it.b-it.a)));if(p<=0)return;const o=partial(P,p);if(o.length<2)return;
  ctx.save();ctx.globalAlpha=al;ctx.lineJoin='round';ctx.lineCap='round';
  if(it.kind==='sea'){poly(o);ctx.strokeStyle=c;ctx.globalAlpha=al*.3;ctx.lineWidth=2;ctx.stroke();ctx.globalAlpha=al;ctx.setLineDash([1,13]);ctx.lineWidth=6;ctx.strokeStyle=DARK;ctx.lineWidth=9;ctx.stroke();ctx.strokeStyle=c;ctx.lineWidth=5;ctx.stroke();ctx.setLineDash([]);
    const since=(f-it.b)*d;if(since<1.6){ctx.globalAlpha=al*(1-clamp(since/1.6));const q=o[o.length-1];ship(q[0],q[1],heading(o),c,it.raft);}}
  else{const w=it.w||10;if(it.dash)ctx.setLineDash([w*1.7,w*1.3]);poly(o);ctx.strokeStyle=DARK;ctx.lineWidth=w+6;ctx.stroke();ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke();ctx.setLineDash([]);
    const q=o[o.length-1],h=heading(o),s=w*1.5+10;ctx.translate(q[0],q[1]);ctx.rotate(h);ctx.beginPath();ctx.moveTo(s*.9,0);ctx.lineTo(-s*.5,-s*.7);ctx.lineTo(-s*.2,0);ctx.lineTo(-s*.5,s*.7);ctx.closePath();ctx.fillStyle=c;ctx.strokeStyle=DARK;ctx.lineWidth=3;ctx.stroke();ctx.fill();}
  ctx.restore();}
function swords(x,y,s,c){ctx.save();ctx.translate(x,y);ctx.lineCap='round';for(const r of[-1,1]){ctx.save();ctx.rotate(r*Math.PI/4);ctx.strokeStyle=DARK;ctx.lineWidth=s*.34;ctx.beginPath();ctx.moveTo(0,-s);ctx.lineTo(0,s*.8);ctx.stroke();ctx.strokeStyle=c;ctx.lineWidth=s*.16;ctx.stroke();ctx.lineWidth=s*.16;ctx.beginPath();ctx.moveTo(-s*.35,s*.45);ctx.lineTo(s*.35,s*.45);ctx.stroke();ctx.restore();}ctx.restore();}
function drSite(it,al,f,d,t){
  const p=proj(it.at),c=COL[it.c],u=clamp((f-it.a)*d/.5),k=back(u)*(it.big?1.8:1),since=(f-it.a)*d;if(u<=0)return;
  ctx.save();ctx.globalAlpha=al;
  if(since<2.2){const r=clamp(since/2.2);ctx.beginPath();ctx.arc(p[0],p[1],12+70*eout(r),0,TAU);ctx.strokeStyle=c;ctx.globalAlpha=al*(1-r);ctx.lineWidth=3;ctx.stroke();ctx.globalAlpha=al;}
  ctx.translate(p[0],p[1]);ctx.scale(k,k);ctx.lineWidth=3;ctx.strokeStyle=DARK;ctx.fillStyle=c;
  if(it.kind==='star'){ctx.beginPath();for(let i=0;i<10;i++){const r=i%2?7:17,a=-Math.PI/2+i*Math.PI/5;ctx.lineTo(Math.cos(a)*r,Math.sin(a)*r);}ctx.closePath();ctx.stroke();ctx.fill();}
  else if(it.kind==='fort'){ctx.beginPath();ctx.rect(-11,-11,22,22);for(const[a,b]of[[-1,-1],[1,-1],[1,1],[-1,1]])ctx.rect(a*11-5,b*11-5,10,10);ctx.stroke();ctx.fill();ctx.fillStyle=DARK;ctx.fillRect(-5,-5,10,10);}
  else if(it.kind==='city'){ctx.beginPath();ctx.arc(0,0,18,0,TAU);ctx.strokeStyle=c;ctx.lineWidth=3;ctx.stroke();ctx.beginPath();ctx.arc(0,0,10,0,TAU);ctx.strokeStyle=DARK;ctx.stroke();ctx.fill();}
  else if(it.kind==='battle'){ctx.beginPath();ctx.arc(0,0,20,0,TAU);ctx.fillStyle=DARK;ctx.fill();ctx.strokeStyle=c;ctx.lineWidth=3;ctx.stroke();swords(0,0,13,PAPER);}
  else{ctx.beginPath();ctx.arc(0,0,8,0,TAU);ctx.stroke();ctx.fill();}
  ctx.restore();
  const la=al*clamp((since-.25)/.6);if(la<=0||!it.label)return;
  const L=it.label.toUpperCase(),fL=`700 ${it.big?40:32}px ${DISP}`,fS=`400 17px ${MONO}`,wL=tw(L,fL,1),wS=it.sub?tw(it.sub,fS,0):0,W=Math.max(wL,wS),gap=(it.big?40:26);
  const sides=[it.side||'r','r','l','b','t'].filter((v,i,a)=>a.indexOf(v)===i);
  const cands=sides.map(side=>{let x=p[0],y=p[1],al2='left';
    if(side==='r')x+=gap;else if(side==='l'){x-=gap;al2='right';}else if(side==='t'){y-=gap+(it.sub?34:14);al2='center';}else{y+=gap+16;al2='center';}
    const ly=y-(it.sub&&(side==='r'||side==='l')?13:0),sy=y+(side==='r'||side==='l'?20:32);
    const x0=al2==='left'?x:al2==='right'?x-W:x-W/2,y0=ly-20,y1=it.sub?sy+12:ly+20;
    return{r:[x0,y0,x0+W,y1],draw:()=>{ctx.globalAlpha=la;txt(L,x,ly,{f:fL,ls:1,al:al2,c:BONE});if(it.sub)txt(it.sub,x,sy,{f:fS,al:al2,c:TH.sub});}};});
  qlab(it.big?6:5,cands,true);}
function drUnit(it,al,f,d){
  const A=proj(it.from),B=proj(it.to),u=ease(clamp((f-it.a)/(it.b-it.a))),x=A[0]+(B[0]-A[0])*u,y=A[1]+(B[1]-A[1])*u,c=COL[it.c];
  ctx.save();ctx.globalAlpha=al*.55;ctx.setLineDash([8,8]);ctx.strokeStyle=c;ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(A[0],A[1]);ctx.lineTo(x,y);ctx.stroke();ctx.setLineDash([]);
  ctx.globalAlpha=al;ctx.translate(x,y);ctx.fillStyle='rgba(0,0,0,.22)';ctx.fillRect(-34,-17,76,44);ctx.fillStyle=c;ctx.strokeStyle=DARK;ctx.lineWidth=3;ctx.fillRect(-38,-22,76,44);ctx.strokeRect(-38,-22,76,44);
  ctx.beginPath();if(it.cav){ctx.moveTo(-38,22);ctx.lineTo(38,-22);}else{ctx.moveTo(-38,-22);ctx.lineTo(38,22);ctx.moveTo(-38,22);ctx.lineTo(38,-22);}ctx.lineWidth=3;ctx.stroke();ctx.restore();
  if(it.label){ctx.globalAlpha=al;txt(it.label.toUpperCase(),x,y+(it.lu?-46:48),{f:`700 28px ${DISP}`,ls:1,al:'center',c:BONE});ctx.globalAlpha=1;}}
function drClash(it,al,f,d,t){const p=proj(it.at),since=(f-it.a)*d;ctx.save();ctx.globalAlpha=al;ctx.translate(p[0],p[1]);
  for(let i=0;i<2;i++){const r=((since*.8+i*.5)%1);ctx.beginPath();ctx.arc(0,0,20+90*r,0,TAU);ctx.strokeStyle=`rgba(255,90,78,${(1-r)*.8})`;ctx.lineWidth=4;ctx.stroke();}
  ctx.strokeStyle='rgba(255,220,150,.9)';ctx.lineWidth=3;for(let i=0;i<12;i++){const a=i*TAU/12+.2,r0=30+6*Math.sin(t*9+i),r1=52+10*Math.sin(t*7+i*2);ctx.beginPath();ctx.moveTo(Math.cos(a)*r0,Math.sin(a)*r0);ctx.lineTo(Math.cos(a)*r1,Math.sin(a)*r1);ctx.stroke();}
  ctx.beginPath();ctx.arc(0,0,26,0,TAU);ctx.fillStyle=DARK;ctx.fill();swords(0,0,17,PAPER);ctx.restore();}
function drFire(it,al,f,d,t){const p=proj(it.at);ctx.save();ctx.globalAlpha=al;
  for(let i=0;i<9;i++){const ox=Math.sin(t*2.3+i*1.7)*28+(i-4)*9,oy=-Math.abs(Math.sin(t*3.1+i))*30-i*3,r=34+14*Math.sin(t*5+i);const g=ctx.createRadialGradient(p[0]+ox,p[1]+oy,0,p[0]+ox,p[1]+oy,r);g.addColorStop(0,'rgba(255,190,70,.7)');g.addColorStop(.5,'rgba(230,80,10,.4)');g.addColorStop(1,'rgba(255,60,0,0)');ctx.fillStyle=g;ctx.beginPath();ctx.arc(p[0]+ox,p[1]+oy,r,0,TAU);ctx.fill();}
  ctx.globalCompositeOperation='source-over';for(let i=0;i<6;i++){const v=((t*.35+i/6)%1),x=p[0]+Math.sin(i*2.1+t)*24+v*60,y=p[1]-40-v*170;ctx.beginPath();ctx.arc(x,y,18+v*40,0,TAU);ctx.fillStyle=`rgba(70,60,50,${.4*(1-v)})`;ctx.fill();}ctx.restore();}
function drStorm(it,al,f,d,t){const p=proj(it.at),R=it.r;ctx.save();ctx.globalAlpha=al*.85;ctx.translate(p[0],p[1]);ctx.rotate(-t*1.6);ctx.lineCap='round';
  for(let a=0;a<4;a++){ctx.beginPath();for(let s=0;s<=1;s+=.04){const r=R*(.18+.82*s),ang=a*TAU/4+s*3.2;ctx.lineTo(Math.cos(ang)*r,Math.sin(ang)*r);}ctx.strokeStyle=TH.storm;ctx.lineWidth=R*.09;ctx.stroke();}
  ctx.beginPath();ctx.arc(0,0,R*.12,0,TAU);ctx.fillStyle=OCEAN;ctx.fill();ctx.restore();}
function drWoods(it,al){const r=rng(11),c=proj(it.at),e=proj([it.at[0]+it.r,it.at[1]]),R=Math.abs(e[0]-c[0]);ctx.save();ctx.globalAlpha=al;
  for(let i=0;i<it.n;i++){const a=r()*TAU,d=Math.sqrt(r())*R*1.3,x=c[0]+Math.cos(a)*d*1.4,y=c[1]+Math.sin(a)*d*.8;if(Math.hypot(x-c[0],y-c[1])<R*.28)continue;const s=10+r()*10;ctx.beginPath();ctx.arc(x,y+3,s,0,TAU);ctx.fillStyle='rgba(70,50,25,.25)';ctx.fill();ctx.beginPath();ctx.arc(x,y,s,0,TAU);ctx.fillStyle=TH.tree[0];ctx.fill();ctx.beginPath();ctx.arc(x-s*.3,y-s*.3,s*.45,0,TAU);ctx.fillStyle=TH.tree[1];ctx.fill();}ctx.restore();}
function drRiver(it,al){const P=it.pts.map(p=>proj(p));ctx.save();ctx.globalAlpha=al;ctx.lineCap='round';ctx.lineJoin='round';ctx.beginPath();curveOpen(P);ctx.strokeStyle=TH.riv2[0];ctx.lineWidth=12;ctx.stroke();ctx.strokeStyle=TH.riv2[1];ctx.lineWidth=4;ctx.stroke();ctx.restore();}
function drText(it,al){const p=proj(it.at),c=COL[it.c]||BONE,fnt=it.italic?`400 ${Math.round((it.s||24)*.78)}px ${MONO}`:`700 ${(it.s||24)+4}px ${DISP}`,ls=it.italic?0:(it.ls||0)*.6,w=tw(it.txt,fnt,ls);
  qlab(it.c==='SEA'?1:3,[{r:[p[0]-w/2,p[1]-16,p[0]+w/2,p[1]+16],draw:()=>{ctx.globalAlpha=al;txt(it.txt,p[0],p[1],{f:fnt,ls,al:'center',c,halo:it.c!=='SEA',hw:6});}}]);}
function drCarve(it,al,f,d){const p=proj(it.at),u=clamp((f-it.a)*d/2.4),n=Math.ceil(it.txt.length*u),s=it.txt.slice(0,n);ctx.save();ctx.globalAlpha=al;
  ctx.font=`800 76px ${DISP}`;ctx.letterSpacing='14px';const w=ctx.measureText(it.txt).width+60;
  ctx.fillStyle='#3a2a1b';ctx.strokeStyle='#1a120b';ctx.lineWidth=4;ctx.beginPath();ctx.roundRect(p[0]-w/2,p[1]-56,w,108,6);ctx.fill();ctx.stroke();
  ctx.strokeStyle='rgba(0,0,0,.25)';ctx.lineWidth=2;for(let i=0;i<5;i++){ctx.beginPath();ctx.moveTo(p[0]-w/2+8,p[1]-40+i*20);ctx.bezierCurveTo(p[0]-w/6,p[1]-46+i*20,p[0]+w/6,p[1]-34+i*20,p[0]+w/2-8,p[1]-40+i*20);ctx.stroke();}
  ctx.textAlign='left';ctx.textBaseline='middle';const x0=p[0]-w/2+30;ctx.fillStyle='rgba(255,230,190,.25)';ctx.fillText(s,x0,p[1]+3);ctx.fillStyle='#120b06';ctx.fillText(s,x0,p[1]);ctx.restore();ctx.letterSpacing='0px';}
const DRAW={zone:drZone,route:drRoute,site:drSite,unit:drUnit,clash:drClash,fire:drFire,storm:drStorm,woods:drWoods,river:drRiver,text:drText,carve:drCarve};
const ORDER=['zone','river','woods','route','unit','fire','storm','clash','site','text','carve'];
let LBL=[],LQ=[];
function tw(text,font,ls){ctx.font=font;ctx.letterSpacing=(ls||0)+'px';const w=ctx.measureText(text).width;ctx.letterSpacing='0px';return w;}
function qlab(pri,cands,force){LQ.push({pri,cands,force});}
function reserved(){const r=[];if(EXPORT){r.push([0,0,640,200],[VW-350,40,VW,280],[VW-420,VH-350,VW,VH],[0,VH-60,420,VH]);}
  else{const k=VH/innerHeight;r.push([0,0,(innerWidth<600?260:520)*k,(innerWidth<600?260:200)*k],[VW-(innerWidth<600?380:560)*k,0,VW,(innerWidth<600?70:150)*k],[0,VH-(innerWidth<600?230:200)*k,VW*(innerWidth<600?1:.62),VH],[VW-360,VH-360,VW,VH]);}return r;}
function flushLabels(){const placed=reserved(),pad=6,hit=(a)=>placed.some(b=>a[0]<b[2]+pad&&a[2]+pad>b[0]&&a[1]<b[3]+pad&&a[3]+pad>b[1]);
  LQ.sort((a,b)=>b.pri-a.pri);for(const L of LQ){let c=L.cands.find(c=>!hit(c.r));if(!c){if(!L.force)continue;c=L.cands[0];}placed.push(c.r);ctx.save();c.draw();ctx.restore();ctx.globalAlpha=1;}LQ=[];}
function drawItems(s,f,mult,t){const d=s.dur;LBL=[];for(const ty of ORDER){if(ty==='site'){const zl=LBL;LBL=[];for(const g of zl){ctx.save();g();ctx.restore();}}for(const it of s.items)if(it.t===ty){const al=alphaOf(it,f,d)*mult;if(al>0.003){ctx.save();DRAW[ty](it,al,f,d,t);ctx.restore();ctx.globalAlpha=1;}}}
  const zl=LBL;LBL=[];for(const g of zl){ctx.save();g();ctx.restore();}}

// ---- relief: old-chart mountain ranges ----
function drawMountains(z){if(z>8)return;const a=clamp((8-z)/2);ctx.save();ctx.globalAlpha=a;ctx.lineJoin='round';
  for(const R of RANGES){const P=R.pts.map(p=>proj(p));let acc=0;const r=rng(R.seed||3);const sz=clamp(9+z*4,10,24),gap=sz*1.25;
    for(let i=1;i<P.length;i++){const A=P[i-1],B=P[i],L=Math.hypot(B[0]-A[0],B[1]-A[1]);if(!L)continue;
      let d=gap-acc;while(d<L){const x=A[0]+(B[0]-A[0])*d/L+(r()-.5)*sz*1.2,y=A[1]+(B[1]-A[1])*d/L+(r()-.5)*sz*.9,h=sz*(.7+r()*.6),w=h*1.15;
        if(x>-40&&x<VW+40&&y>-40&&y<VH+40){ctx.beginPath();ctx.moveTo(x-w/2,y);ctx.lineTo(x-w*.06,y-h);ctx.lineTo(x+w/2,y);ctx.closePath();ctx.fillStyle=TH.mount[0];ctx.fill();
          ctx.beginPath();ctx.moveTo(x-w*.06,y-h);ctx.lineTo(x+w/2,y);ctx.lineTo(x+w*.12,y);ctx.closePath();ctx.fillStyle=TH.mount[1];ctx.fill();
          ctx.beginPath();ctx.moveTo(x-w/2,y);ctx.lineTo(x-w*.06,y-h);ctx.lineTo(x+w/2,y);ctx.strokeStyle=TH.coast+'.55)';ctx.lineWidth=1.2;ctx.stroke();}
        d+=gap*(.8+r()*.5);}acc=(acc+L)%gap;}}
  ctx.restore();}
let INSK='',INSP=null;const insetP=d3.geoConicConformal().parallels([25,55]).rotate([95,0]),insetPath=d3.geoPath(insetP);
function drawInset(c,x,y,w,h,al){if(al<=0)return;insetP.scale(w*.62).translate([x+w*.5,y+h*.56]).center([0,40]).clipExtent([[x,y],[x+w,y+h]]);
  ctx.save();ctx.globalAlpha=al;ctx.fillStyle=TH.panel;ctx.strokeStyle=TH.panelEdge;ctx.lineWidth=1.5;ctx.beginPath();ctx.roundRect(x,y,w,h,8);ctx.fill();ctx.stroke();
  ctx.save();ctx.beginPath();ctx.roundRect(x,y,w,h,8);ctx.clip();ctx.fillStyle=OCEAN;ctx.fillRect(x,y,w,h);const ik=[x,y,w,h].join();if(ik!==INSK){INSK=ik;INSP=new Path2D(insetPath(LANDL[2])||'');}const lp=INSP;ctx.fillStyle=LANDC;ctx.fill(lp);ctx.strokeStyle=TH.coast+'.5)';ctx.lineWidth=.8;ctx.stroke(lp);
  const box=[[0,0],[VW,0],[VW,VH],[0,VH]].map(q=>proj.invert(q)).filter(Boolean).map(g=>insetP(g));
  if(box.length===4){ctx.beginPath();box.forEach((q,i)=>i?ctx.lineTo(q[0],q[1]):ctx.moveTo(q[0],q[1]));ctx.closePath();const bw=Math.abs(box[1][0]-box[0][0]);
    if(bw<10){const cx=(box[0][0]+box[2][0])/2,cy=(box[0][1]+box[2][1])/2;ctx.beginPath();ctx.arc(cx,cy,7,0,TAU);}
    ctx.fillStyle=TH.gold;ctx.globalAlpha=al*.25;ctx.fill();ctx.globalAlpha=al;ctx.strokeStyle=ACC;ctx.lineWidth=2.5;ctx.stroke();}
  ctx.restore();ctx.restore();}
const ERA=[1490,1612];
function yearAt(s,f){if(!s.yr)return null;return Math.round(s.yr[0]+(s.yr[1]-s.yr[0])*clamp((f-.08)/.84));}
function drawEra(s,f,al){const y=yearAt(s,f);if(y==null||al<=0)return;const w=720,x=(EXPORT?VW/2:VW*.56)-w/2,yy=64;ctx.save();ctx.globalAlpha=al;
  ctx.strokeStyle=TH.coast+'.5)';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x,yy);ctx.lineTo(x+w,yy);ctx.stroke();
  for(let k=1500;k<=1610;k+=10){const px=x+(k-ERA[0])/(ERA[1]-ERA[0])*w;ctx.beginPath();ctx.moveTo(px,yy-(k%50?5:10));ctx.lineTo(px,yy+(k%50?5:10));ctx.stroke();if(k%50===0)txt(String(k),px,yy+28,{f:`400 15px ${MONO}`,al:'center',c:TH.sub});}
  const sx=x+(s.yr[0]-ERA[0])/(ERA[1]-ERA[0])*w,ex=x+(s.yr[1]-ERA[0])/(ERA[1]-ERA[0])*w;ctx.strokeStyle=ACC;ctx.lineWidth=5;ctx.beginPath();ctx.moveTo(sx,yy);ctx.lineTo(Math.max(ex,sx+3),yy);ctx.stroke();
  const px=x+(y-ERA[0])/(ERA[1]-ERA[0])*w;ctx.fillStyle=ACC;ctx.beginPath();ctx.arc(px,yy,8,0,TAU);ctx.fill();txt(String(y),px,yy-26,{f:`800 34px ${DISP}`,al:'center',c:BONE});ctx.restore();}

// ---- claims ----
function claimTimes(){const at=([id,f])=>{const q=SCENES.find(x=>x.id===id);return q.t0+f*q.dur;};for(const c of CLAIMS){c.t0=at(c.from);c.t1=c.to?at(c.to):null;}}
claimTimes();
function claimAlpha(c,t){if(t<c.t0)return 0;let a=clamp((t-c.t0)/1.6);if(c.t1!=null)a*=1-clamp((t-c.t1)/1.6);return a;}
function drawClaims(t,z){const la=clamp((3.6-z)/1.2);for(const c of CLAIMS){const al=claimAlpha(c,t);if(al<=0)continue;const col=COL[c.c],P=c.pts.map(p=>proj(p));
  const fz=.15+.85*clamp((5-z)/2.5);const nk=c.c==='NT'?.6:1;ctx.save();ctx.beginPath();curve(P);ctx.globalAlpha=al*.12*fz*nk;ctx.fillStyle=col;ctx.fill();ctx.globalAlpha=al*.45*fz*nk;ctx.fillStyle=hatch(col);ctx.fill();
  ctx.globalAlpha=al*.4;ctx.strokeStyle=DARK;ctx.lineWidth=5;ctx.stroke();ctx.globalAlpha=al;ctx.strokeStyle=col;ctx.lineWidth=2.5;ctx.stroke();ctx.restore();
  if(la>0){const p=proj(c.at),fnt=`700 24px ${DISP}`,w=tw(c.label,fnt,3),aa=al*la;qlab(0,[{r:[p[0]-w/2,p[1]-14,p[0]+w/2,p[1]+14],draw:()=>{ctx.globalAlpha=aa;txt(c.label,p[0],p[1],{f:fnt,ls:3,al:'center',c:col});}}]);}}}

// ---- HUD ----
function hud(s,f,al,si,t){if(al<=0)return;const d=s.dur,ts=f*d;ctx.globalAlpha=al;
  if(s.card){const ca=clamp((ts-.4)/1.1)*(si===SCENES.length-1?1:1-clamp((ts-(d-1.2))/1));ctx.globalAlpha=ca*al;ctx.fillStyle=TH.card;ctx.fillRect(0,0,VW,VH);
    txt(s.card.kicker,VW/2,VH/2-150,{f:`600 24px ${MONO}`,ls:4,al:'center',c:ACC,halo:false});
    const ttl=s.card.title.toUpperCase();let fs=150;ctx.font=`800 ${fs}px ${DISP}`;ctx.letterSpacing='4px';while(ctx.measureText(ttl).width>Math.min(1640,VW*.9))fs-=4,ctx.font=`800 ${fs}px ${DISP}`;ctx.letterSpacing='0px';
    txt(ttl,VW/2,VH/2-20,{f:`800 ${fs}px ${DISP}`,ls:4,al:'center',c:BONE,halo:false});
    ctx.fillStyle=ACC;ctx.fillRect(VW/2-50,VH/2+62,100,4);
    let sf=26;ctx.font=`400 ${sf}px ${MONO}`;while(sf>12&&ctx.measureText(s.card.sub).width>VW*.9)sf-=1,ctx.font=`400 ${sf}px ${MONO}`;txt(s.card.sub,VW/2,VH/2+124,{f:`400 ${sf}px ${MONO}`,al:'center',c:TH.sub,halo:false});ctx.globalAlpha=1;return;}
  txt(s.date.toUpperCase(),80,110,{f:`800 112px ${DISP}`,ls:2,c:BONE,bl:'alphabetic'});ctx.fillStyle=ACC;ctx.fillRect(84,124,64,4);
  txt(s.where.toUpperCase(),84,162,{f:`600 19px ${MONO}`,ls:2.5,c:TH.sub});
  const li=clamp((ts-.6)/.7)*(1-clamp((ts-7)/.8));if(li>0){ctx.globalAlpha=al*li;const dx=(1-eout(clamp((ts-.6)/.7)))*-60;
    txt('CHAPTER '+String(s.n).padStart(2,'0'),84+dx,VH-158,{f:`600 20px ${MONO}`,ls:3,c:ACC});txt(s.title.toUpperCase(),80+dx,VH-96,{f:`800 72px ${DISP}`,ls:2,c:BONE,hw:9});ctx.globalAlpha=al;}
  const keys=[...new Set([...s.items.map(i=>i.c),...CLAIMS.filter(c=>claimAlpha(c,t)>.5).map(c=>c.c)].filter(c=>NAME[c]))].sort((a,b)=>Object.keys(NAME).indexOf(a)-Object.keys(NAME).indexOf(b));
  if(keys.length){const h=26+keys.length*40,x=VW-330;ctx.fillStyle=TH.panel;ctx.strokeStyle=TH.panelEdge;ctx.lineWidth=1.5;ctx.beginPath();ctx.roundRect(x,56,270,h,8);ctx.fill();ctx.stroke();
    keys.forEach((k,i)=>{ctx.fillStyle=COL[k];ctx.fillRect(x+22,78+i*40,18,18);txt(NAME[k].toUpperCase(),x+54,88+i*40,{f:`600 16px ${MONO}`,ls:1.5,c:BONE,halo:false});});}
  ctx.globalAlpha=1;}
function brand(){}
function brandX(z,s,f,al){txt(MARK,VW-80,VH-80,{f:`600 20px ${MONO}`,al:'right',c:BONE});
  txt(SERIES.toUpperCase(),VW-80,VH-50,{f:`600 20px ${DISP}`,ls:2,al:'right',c:TH.sub});
  txt('Modern state lines shown for reference',80,VH-34,{f:`400 13px ${MONO}`,c:TH.sub,halo:false});const ia=clamp((z-1.6)/.8);if(ia<1){ctx.globalAlpha=1-ia;compass(VW-190,VH-250,82);ctx.globalAlpha=1;}drawInset(null,VW-80-300,VH-130-190,300,190,ia);if(!s.card)drawEra(s,f,al);}

// ---- frame ----
function sceneAt(t){let i=0;while(i<SCENES.length-1&&t>=SCENES[i+1].t0)i++;return i;}
let FREE=null;
function render(t){
  t=clamp(t,0,TOTAL-1e-3);if(!grain)makeGrain();
  const sc=cv.width/VW;ctx.setTransform(sc,0,0,sc,0,0);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';
  LQ=[];const si=sceneAt(t),s=SCENES[si],f=(t-s.t0)/s.dur,ts=t-s.t0,c=FREE||camAt(si,f);setCam(c);drawMap(c[2]);drawMountains(c[2]);drawClaims(t,c[2]);
  if(si>0){const m=1-clamp(ts/1.2);if(m>0)drawItems(SCENES[si-1],1,m,t);}
  drawItems(s,f,1,t);flushLabels();
  if(!EXPORT||true){ctx.fillStyle=grain;ctx.globalAlpha=1;ctx.fillRect(0,0,VW,VH);}
  if(!vg){vg=ctx.createRadialGradient(VW/2,VH/2,Math.min(VW,VH)*.35,VW/2,VH/2,Math.max(VW,VH)*.62);vg.addColorStop(0,'rgba(0,0,0,0)');vg.addColorStop(1,TH.vig);}ctx.fillStyle=vg;ctx.fillRect(0,0,VW,VH);
  if(EXPORT){const hin=clamp(ts/.8);if(si>0&&hin<1&&!SCENES[si-1].card)hud(SCENES[si-1],1,1-hin,si-1,t);hud(s,f,s.card?1:hin,si,t);brandX(c[2],s,f,s.card?0:hin);
  const fb=Math.max(1-clamp(t/1.2),clamp((t-(TOTAL-1.6))/1.4));if(fb>0){ctx.globalAlpha=fb;ctx.fillStyle='#000';ctx.fillRect(0,0,VW,VH);ctx.globalAlpha=1;}}
  else{const z=c[2],ia=clamp((z-1.6)/.8);if(VW>=1300){if(ia<1){ctx.globalAlpha=1-ia;compass(VW-150,VH-235,64);ctx.globalAlpha=1;}drawInset(null,VW-60-260,VH-150-165,260,165,ia);if(!s.card)drawEra(s,f,clamp(ts/.8));}if(s.card)hud(s,f,1,si,t);}
}

