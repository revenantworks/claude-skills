"use strict";
/* ORIGINS, episode one. Full-screen film: three.js particles + bloom, recorded narration, generated score. */
const SC = __SCENES__;
const T3 = window.THREE, $ = s => document.querySelector(s);
const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, lerp = (a, b, k) => a + (b - a) * k;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const MOBILE = matchMedia('(pointer: coarse)').matches || Math.min(innerWidth, innerHeight) < 620;
const N = MOBILE ? 52000 : 120000;
let TOTAL = 0; for (const s of SC) TOTAL = Math.max(TOTAL, s.t0 + s.dur);
const sceneAt = t => { let i = 0; while (i < SC.length - 1 && t >= SC[i + 1].t0) i++; return i; };
const SCENES = SC; // the score reads these names

/* ---------- renderer ---------- */
const canvas = $('#gl');
let R = null, GLOK = !!T3;
try { if (GLOK) R = new T3.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false, depth: false }); } catch (e) { GLOK = false; }
if (R && !R.getContext()) GLOK = false;

const GLSL_NOISE = `
vec3 m289(vec3 x){return x-floor(x*(1./289.))*289.;} vec4 m289(vec4 x){return x-floor(x*(1./289.))*289.;}
vec4 perm(vec4 x){return m289(((x*34.)+1.)*x);} vec4 tis(vec4 r){return 1.79284291400159-.85373472095314*r;}
float snoise(vec3 v){const vec2 C=vec2(1./6.,1./3.);const vec4 D=vec4(0.,.5,1.,2.);
 vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.-g;vec3 i1=min(g.xyz,l.zxy);vec3 i2=max(g.xyz,l.zxy);
 vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-D.yyy;i=m289(i);
 vec4 p=perm(perm(perm(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
 float n_=.142857142857;vec3 ns=n_*D.wyz-D.xzx;vec4 j=p-49.*floor(p*ns.z*ns.z);vec4 x_=floor(j*ns.z);vec4 y_=floor(j-7.*x_);
 vec4 x=x_*ns.x+ns.yyyy;vec4 y=y_*ns.x+ns.yyyy;vec4 h=1.-abs(x)-abs(y);vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
 vec4 s0=floor(b0)*2.+1.;vec4 s1=floor(b1)*2.+1.;vec4 sh=-step(h,vec4(0.));vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
 vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
 vec4 nm=tis(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));p0*=nm.x;p1*=nm.y;p2*=nm.z;p3*=nm.w;
 vec4 m=max(.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.);m=m*m;
 return 42.*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));}
`;

const VS = `
attribute vec4 aR; attribute vec4 aS;
uniform float uMode,uT,uF,uX,uY,uZ,uTime,uPix,uA,uN;
uniform vec3 uCam;
varying vec3 vC; varying float vA;
#define PI 3.14159265
#define TAU 6.2831853
${GLSL_NOISE}
float sq(float x){return exp(-x*x);}
float h1(float n){return fract(sin(n*12.9898)*43758.5453);}
vec3 h3(float n){return fract(sin(vec3(n*12.9898,n*78.233,n*37.719))*vec3(43758.5453,22578.1459,19642.349));}
vec3 sph(vec2 r){float z=r.x*2.-1.,a=r.y*TAU,s=sqrt(max(0.,1.-z*z));return vec3(s*cos(a),z,s*sin(a));}
vec3 heat(float k){k=clamp(k,0.,1.45);
 vec3 c=mix(vec3(.30,.02,.10),vec3(1.,.22,.04),smoothstep(0.,.35,k));
 c=mix(c,vec3(1.,.66,.22),smoothstep(.3,.65,k));c=mix(c,vec3(1.,.96,.88),smoothstep(.6,.95,k));
 return mix(c,vec3(.72,.88,1.25),smoothstep(.95,1.45,k));}
vec3 cmb(vec3 d){float n=snoise(d*2.6)*.55+snoise(d*6.3)*.3+snoise(d*14.)*.15;n=n*.5+.5;
 vec3 c=mix(vec3(.03,.10,.55),vec3(.15,.55,1.),smoothstep(.22,.45,n));c=mix(c,vec3(1.,.86,.42),smoothstep(.45,.58,n));
 return mix(c,vec3(1.,.32,.08),smoothstep(.58,.8,n));}
vec3 rainbow(float h){vec3 k=clamp(abs(fract((1.-h)*.78+vec3(0.,.6667,.3333))*6.-3.)-1.,0.,1.);return k;}
vec3 rot(vec3 p,float a,float b){p=vec3(p.x*cos(a)-p.z*sin(a),p.y,p.x*sin(a)+p.z*cos(a));return vec3(p.x,p.y*cos(b)-p.z*sin(b),p.y*sin(b)+p.z*cos(b));}
void star(out vec3 p,out vec3 c,out float s,out float a){p=sph(aR.xy)*(1500.+aR.z*2500.);c=mix(vec3(.7,.82,1.),vec3(1.,.8,.58),aR.w)*1.4;
 s=4.+pow(aS.x,12.)*26.;a=(.3+.7*aS.y)*(.7+.3*sin(uTime*(1.+aS.z*3.)+aS.y*60.));}
void main(){
 vec3 p=vec3(0.),c=vec3(1.);float s=3.,a=1.;
 float idx=floor(aS.w*uN+.5);
 if(uMode<.5){ /* open: a spiral galaxy in deep space */
  if(aR.x<.5){star(p,c,s,a);}
  else{float rad=pow(aR.y,.6)*560.;float arm=floor(aR.z*2.)*PI;float ang=rad*.0105+arm+(aS.x-.5)*(1.1-.7*rad/560.)-uTime*.012;
   p=vec3(cos(ang)*rad,(aS.y-.5)*70.*exp(-rad/150.),sin(ang)*rad);p=rot(p,.3,.55)+vec3(0.,0.,-900.);
   float core=exp(-rad/80.);c=mix(vec3(.42,.72,1.),vec3(1.,.78,.5),core)*(.7+core*3.);
   if(aS.z<.04)c=vec3(1.,.3,.62)*1.6;s=4.+aS.w*6.;a=.5;}
 }else if(uMode<1.5){ /* cold: the seed, then the bang (uX = bang time) */
  float dt=uT-uX;vec3 d=sph(aR.xy);
  if(dt<0.){float pre=clamp((uT-uY)/max(uX-uY,1.),0.,1.);p=d*aR.z*(.25+pre*1.15)*(1.+.2*sin(uTime*2.+aR.w*9.));
   c=vec3(.75,.86,1.)*(.35+pre*pre*1.8);s=1.4;a=step(aS.x,.0015+pre*pre*.012)*pre*(.35+.65*pre);}
  else{vec3 nd=normalize(d+.5*vec3(snoise(d*2.1+aS.x*.2),snoise(d*2.1+7.1),snoise(d*2.1+13.7)));
   float v=pow(aR.z,1.7)*950.+25.;float dist=v*(1.-exp(-dt*.85))+dt*5.;p=nd*dist;
   float k=exp(-dt*.26)*(1.3-aR.z*.6)*(.8+.4*aS.y);c=heat(k)*(1.+1.6*exp(-dt*1.8));
   s=3.+aS.z*9.+dt*1.1;a=(.2+.8*exp(-dt*.1))*.5*(.22+.78*smoothstep(.8,4.5,dt));}
 }else if(uMode<2.5){ /* calendar: the year as a ring; uX = how far through the year */
  float m=floor(aR.y*12.),fr=fract(aR.y*12.);
  float mk=floor(min(uX,.99999)*12.),mf=fract(min(uX,.99999)*12.);float angM=(mk+.05+.9*mf)/12.*TAU;
  if(aR.x<.25){star(p,c,s,a);a*=.6;}
  else if(aR.x<.9){float ang=(m+.05+.9*fr)/12.*TAU,Rr=160.+(aR.z-.5)*9.;
   p=vec3(sin(ang)*Rr,(aR.w-.5)*5.,-cos(ang)*Rr);vec3 mc=mix(vec3(.15,.62,1.),vec3(1.,.5,.12),m/11.);
   float lit=step(aR.y,uX);c=mix(mc*.12,mc*.85,lit);float dm=abs(ang-angM);c+=vec3(1.,.93,.82)*exp(-dm*dm*900.)*2.;s=3.+aS.x*2.;a=.6;}
  else{float tr=pow(aS.x,2.)*.5;float an=angM-tr;p=vec3(sin(an)*160.,0.,-cos(an)*160.)+sph(aS.yz)*aR.z*(2.+tr*24.);
   c=vec3(1.,.9,.7)*(1.4-tr*2.4);s=2.6;a=.32;}
 }else if(uMode<3.5){ /* galaxies recede (uX = scale), then run backwards (uY) */
  if(aR.x<.2){star(p,c,s,a);}
  else{float gi=floor(aR.y*90.);vec3 hh=h3(gi+3.);vec3 cd=sph(hh.xy);float d0=90.+hh.z*720.;
   float rad=pow(aR.z,1.4)*(9.+hh.x*10.);float ang=rad*.35+floor(aR.w*2.)*PI+(aS.x-.5)*.7;
   vec3 lo=rot(vec3(cos(ang)*rad,(aS.y-.5)*2.,sin(ang)*rad),hh.x*TAU,hh.y*PI);
   p=cd*d0*uX+lo*mix(1.,.04,uY);float red=clamp((uX-1.)*d0/320.,0.,1.)*(1.-uY);
   vec3 base=mix(vec3(.55,.75,1.),vec3(1.,.85,.6),exp(-rad/4.));c=mix(base,vec3(1.,.22,.08),red)*(1.2+uY*uY*5.);s=3.+aS.z*2.;a=.6;}
 }else if(uMode<4.5){ /* evidence: spectrum -> afterglow -> hydrogen and helium; uX = beat 0..2, uY = redshift */
  vec3 pA=vec3((aR.x-.5)*560.,(aR.y-.5)*80.,(aR.z-.5)*16.);float ln=0.;
  ln+=sq((aR.x-.18-uY*.12)*150.);ln+=sq((aR.x-.34-uY*.12)*150.);ln+=sq((aR.x-.55-uY*.12)*150.);ln+=sq((aR.x-.71-uY*.12)*150.);
  vec3 cA=rainbow(aR.x)*1.5*(1.-clamp(ln,0.,1.)*.96);
  vec3 dB=sph(aR.zw);vec3 pB=dB*1500.;vec3 cB=cmb(dB)*1.1;
  float he=step(.75,aS.x);vec3 pC=mix(vec3(-120.,0.,0.),vec3(175.,0.,0.),he)+sph(aR.xy)*pow(aR.z,.33)*mix(130.,80.,he);
  vec3 cC=mix(vec3(.15,.85,1.),vec3(1.,.58,.12),he)*1.3;
  float wA=1.-smoothstep(0.,1.,uX),wC=smoothstep(1.,2.,uX),wB=1.-wA-wC;
  p=pA*wA+pB*wB+pC*wC;c=cA*wA+cB*wB+cC*wC;s=3.*wA+30.*wB+3.5*wC;a=.55*wA+.32*wB+.5*wC;
 }else if(uMode<5.5){ /* steady state (left) against the big bang (right); uX = steady state fades */
  if(aR.x<.5){p=vec3(-200.,0.,0.)+(vec3(aR.y,aR.z,aR.w)-.5)*230.;float ph=fract(uTime*.11+aS.x);
   a=sin(ph*PI)*.7*(1.-uX*.85);c=vec3(.6,.8,1.)*(1.+3.*exp(-ph*14.));s=3.5;}
  else{vec3 d=sph(aR.yz);p=vec3(200.,0.,0.)+d*pow(aR.w,.4)*(30.+uT*3.4);c=heat(1.25-uT*.024-aR.w*.35)*1.2;s=3.5;a=.5;}
 }else if(uMode<6.5){ /* raisin bread: space itself expands; uX = scale */
  if(aR.x<.4){float ni=floor(aR.y*343.);vec3 g=vec3(mod(ni,7.),mod(floor(ni/7.),7.),floor(ni/49.))-3.+(h3(ni)-.5)*.5;
   p=g*62.*uX+sph(aR.zw)*aS.x*3.5;c=vec3(1.,.42,.14)*1.8;s=3.5;a=.8;}
  else{p=(vec3(aR.y,aR.z,aR.w)-.5)*7.*62.*uX;c=vec3(1.,.82,.6)*.35;s=4.5;a=.22;}
 }else if(uMode<7.5){ /* first moments: hot soup cooling (uX), quarks bind into threes (uY) */
  float gi=floor(idx/3.),k=mod(idx,3.);
  vec3 fr=(vec3(aR.x,aR.y,aR.z)-.5)*440.;fr+=22.*vec3(snoise(vec3(aR.xy*9.,uTime*.8)),snoise(vec3(aR.yz*9.,uTime*.8+5.)),snoise(vec3(aR.zx*9.,uTime*.8+9.)));
  vec3 ct=(h3(gi+.5)-.5)*440.+6.*vec3(snoise(vec3(gi*.13,uTime*.3,0.)),snoise(vec3(gi*.13,uTime*.3,4.)),0.);
  vec3 off=vec3(cos(k*TAU/3.+uTime*2.5),sin(k*TAU/3.+uTime*2.5),0.)*2.6;
  p=mix(fr,ct+off,uY);vec3 q=k<.5?vec3(1.,.2,.25):(k<1.5?vec3(.25,1.,.35):vec3(.3,.45,1.));
  c=mix(heat(1.45-uX*1.05)*1.3,q*1.5,uY*.85);s=3.2;a=.42;
 }else if(uMode<8.5){ /* inflation: a tiny jittering patch blown up in a blink (uX = boom time) */
  vec3 g=(vec3(aR.x,aR.y,aR.z)-.5)*2.;float e=smoothstep(uX,uX+1.5,uT);float sc=mix(.004,1.,e*e)*(1.+.015*max(uT-uX,0.));
  vec3 jit=vec3(snoise(g*3.+uTime*5.),snoise(g*3.+uTime*5.+4.),snoise(g*3.+uTime*5.+8.))*(1.-e);
  p=(g+jit*.35)*1700.*sc;float fl=snoise(g*2.3)*.5+.5;
  c=mix(vec3(.9,.95,1.)*2.6,mix(vec3(.15,.45,1.),vec3(1.,.55,.18),fl)*1.1,e);s=mix(1.4,5.,e);a=.45;
 }else if(uMode<9.5){ /* matter (cyan) and antimatter (magenta) annihilate from uX; one in a few hundred survives */
  float anti=step(.5,aR.x);float surv=(1.-anti)*step(aS.x,.004);
  vec3 b=(vec3(aR.y,aR.z,aS.y)-.5)*vec3(560.,300.,300.);b.x+=(anti*2.-1.)*(1.-smoothstep(0.,uX,uT))*120.;
  p=b+28.*vec3(snoise(b*.008+uTime*.15),snoise(b*.008+uTime*.15+3.),snoise(b*.008+uTime*.15+6.));
  c=mix(vec3(.1,.9,1.),vec3(1.,.12,.6),anti)*1.2;s=3.;a=.45;
  float dt=uT-(uX+aS.z*6.);
  if(surv<.5){if(dt>0.){float fl=exp(-dt*5.);c=mix(c,vec3(1.,.95,.9)*5.,fl);s=3.+fl*14.;a*=max(0.,1.-dt*1.8)+fl;}}
  else{float gg=smoothstep(uX+9.,uX+20.,uT);c=mix(c,vec3(1.,.74,.3)*3.5,smoothstep(uX,uX+6.,uT));s=4.+3.*smoothstep(uX+4.,uX+8.,uT);a=.9;
   float rr=pow(aR.y,.7)*120.,an=rr*.03+floor(aR.z*2.)*PI-uTime*.05;p=mix(p,vec3(cos(an)*rr,(aR.w-.5)*8.,sin(an)*rr),gg);}
 }else if(uMode<10.5){ /* the first forge: nucleons fuse into helium from uX, furnace cools from uY */
  float gi=floor(idx/4.),k=mod(idx,4.);float he=step(h1(gi+1.31),.25);float li=step(h1(gi+9.1),.003);
  vec3 ct=(h3(gi+2.1)-.5)*380.;vec3 fr=ct+(vec3(aR.x,aR.y,aR.z)-.5)*70.+10.*vec3(snoise(vec3(aR.xy*5.,uTime*.4)),snoise(vec3(aR.yz*5.,uTime*.4)),0.);
  float ts=uX+h1(gi)*9.;float fu=smoothstep(ts,ts+1.2,uT)*he;
  vec3 tet=vec3(k<2.?1.:-1.,mod(k,2.)<.5?1.:-1.,0.)*2.2;p=mix(fr,ct+tet,fu);
  float neu=step(2.,k)*he;c=mix(vec3(1.,.34,.18),vec3(.7,.82,1.),neu)*1.3;
  c+=vec3(1.,.8,.4)*6.*exp(-max(uT-ts-1.2,0.)*3.)*fu;c=mix(c,vec3(.75,.35,1.)*2.,li);
  float cool=smoothstep(uY,uY+6.,uT);c*=mix(1.,.55,cool);s=3.2+fu*1.5;a=.5;
 }else if(uMode<11.5){ /* the edge: a ghostly web that fades out */
  float a1=floor(aR.x*48.),b1=mod(a1+1.+floor(aR.y*4.),48.);vec3 na=(h3(a1+5.3)-.5)*1000.,nb=(h3(b1+5.3)-.5)*1000.;
  float nd=step(aS.x,.3);p=mix(mix(na,nb,aR.z)+sph(aS.yz)*aR.w*14.,na+sph(aS.yz)*pow(aR.w,2.)*45.,nd);
  c=vec3(.45,.5,1.)*(.6+nd*.7)+vec3(.6,.2,.8)*aS.z*.3;s=3.5;a=.38*(1.-uF*.55)*(1.-smoothstep(380.,520.,length(p-uCam))*uF);
 }else if(uMode<12.5){ /* the fog of light lifts at uX and becomes the afterglow */
  vec3 d=sph(aR.xy);float e=smoothstep(uX,uX+4.,uT);
  vec3 pf=uCam+d*(30.+aR.z*700.)+40.*vec3(snoise(d*3.+uTime*.1),snoise(d*3.+uTime*.1+4.),snoise(d*3.+uTime*.1+8.));
  vec3 pb=sph(aR.zw)*1500.;p=mix(pf,pb,e);c=mix(vec3(1.,.52,.2)*(.6+.6*aS.x),cmb(sph(aR.zw))*1.1,e);
  float sp=step(.6,aS.z); /* fine sparks: light caught in the fog, so it reads crisp, not milky */
  s=mix(mix(40.+aS.y*60.,2.5+aS.y*3.,sp),30.,e);a=mix(mix(.0055,.22*(.5+.5*sin(uTime*(2.+aS.y*5.)+aS.x*40.)),sp),.32,e);c*=mix(1.,1.6,sp*(1.-e));
 }else{ /* next: the afterglow seen whole */
  if(aS.x<.3){star(p,c,s,a);}else{vec3 d=sph(aR.xy);p=rot(d,uTime*.04,.35)*210.;c=cmb(d)*1.2;s=6.;a=.55;}
 }
 vec4 mv=modelViewMatrix*vec4(p,1.);float dz=-mv.z;
 float px=s*uPix/max(dz,1.);a*=smoothstep(6.,44.,dz);
 if(px<1.5){a*=px/1.5;px=1.5;}if(px>12.)a*=pow(12./px,1.3);
 gl_PointSize=min(px,96.);vC=c;vA=a*uA;gl_Position=projectionMatrix*mv;
}`;
const FS = `varying vec3 vC;varying float vA;void main(){vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);if(r>1.)discard;
 float g=exp(-r*7.5)*.9+exp(-r*2.2)*.1;gl_FragColor=vec4(vC*vA*g,1.);}`;

/* ---------- scene, particles, background ---------- */
const scene = new (T3 ? T3.Scene : Object)(), camera = T3 ? new T3.PerspectiveCamera(55, 1, 1, 20000) : null;
let PU = null, BGU = null, Post = null, GEO = null, DRAW = N; const FT = [];
if (GLOK) {
  const g = new T3.BufferGeometry(), ra = new Float32Array(N * 4), sa = new Float32Array(N * 4);
  let seed = 9; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
  for (let i = 0; i < N; i++) { for (let k = 0; k < 4; k++) ra[i * 4 + k] = rnd(); for (let k = 0; k < 3; k++) sa[i * 4 + k] = rnd(); sa[i * 4 + 3] = i / N; }
  g.setAttribute('position', new T3.BufferAttribute(new Float32Array(N * 3), 3));
  GEO = g; g.setAttribute('aR', new T3.BufferAttribute(ra, 4)); g.setAttribute('aS', new T3.BufferAttribute(sa, 4));
  PU = { uMode: { value: 0 }, uT: { value: 0 }, uF: { value: 0 }, uX: { value: 0 }, uY: { value: 0 }, uZ: { value: 0 }, uTime: { value: 0 }, uPix: { value: 900 }, uA: { value: 1 }, uN: { value: N }, uCam: { value: new T3.Vector3() } };
  const pts = new T3.Points(g, new T3.ShaderMaterial({ uniforms: PU, vertexShader: VS, fragmentShader: FS, transparent: true, depthTest: false, depthWrite: false, blending: T3.AdditiveBlending }));
  pts.frustumCulled = false; scene.add(pts);
  BGU = { uC1: { value: new T3.Color(0, 0, 0) }, uC2: { value: new T3.Color(0, 0, 0) }, uGC: { value: new T3.Color(0, 0, 0) }, uNeb: { value: 0 }, uGlow: { value: 0 }, uGR: { value: .3 }, uGP: { value: new T3.Vector2(.5, .5) }, uTime: { value: 0 }, uAsp: { value: 1 } };
  const bg = new T3.Mesh(new T3.PlaneGeometry(2, 2), new T3.ShaderMaterial({ uniforms: BGU, depthTest: false, depthWrite: false,
    vertexShader: `varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader: `varying vec2 vUv;uniform vec3 uC1,uC2,uGC;uniform float uNeb,uGlow,uGR,uTime,uAsp;uniform vec2 uGP;
     float hh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
     float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y);}
     float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}
     void main(){vec2 q=(vUv-.5)*vec2(uAsp,1.);float n=fbm(q*2.+vec2(uTime*.008,uTime*.005));float n2=fbm(q*4.6+n*1.7-uTime*.004);
      vec3 c=uC1+uC2*pow(n2,2.4)*uNeb*2.2+uC2*.25*pow(n,3.)*uNeb;vec2 g=(vUv-uGP)*vec2(uAsp,1.);c+=uGC*uGlow*exp(-dot(g,g)/max(uGR*uGR,1e-4));
      gl_FragColor=vec4(c,1.);}` }));
  bg.frustumCulled = false; bg.renderOrder = -1; scene.add(bg);
  Post = makePost();
}

/* ---------- post: two-level bloom, tone map, chromatic fringe, grain, vignette, fade, flash ---------- */
function makePost() {
  const gl = R.getContext(), HDR = R.capabilities.isWebGL2 && !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
  const type = HDR ? T3.HalfFloatType : T3.UnsignedByteType;
  const rt = () => new T3.WebGLRenderTarget(4, 4, { minFilter: T3.LinearFilter, magFilter: T3.LinearFilter, format: T3.RGBAFormat, type, depthBuffer: false, stencilBuffer: false });
  const main = rt(), a1 = rt(), b1 = rt(), a2 = rt(), b2 = rt();
  const fsS = new T3.Scene(), fsC = new T3.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new T3.Mesh(new T3.PlaneGeometry(2, 2), null); quad.frustumCulled = false; fsS.add(quad);
  const V = `varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`;
  const mk = (f, u) => new T3.ShaderMaterial({ vertexShader: V, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false });
  const bright = mk(`varying vec2 vUv;uniform sampler2D t;uniform float thr;void main(){vec3 c=min(texture2D(t,vUv).rgb,vec3(5.));float b=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(thr,thr*2.2,b),1.);}`, { t: { value: null }, thr: { value: .85 } });
  const blur = mk(`varying vec2 vUv;uniform sampler2D t;uniform vec2 d;void main(){vec3 c=texture2D(t,vUv).rgb*.227;
    c+=(texture2D(t,vUv+d*1.385).rgb+texture2D(t,vUv-d*1.385).rgb)*.316;c+=(texture2D(t,vUv+d*3.231).rgb+texture2D(t,vUv-d*3.231).rgb)*.07;gl_FragColor=vec4(c,1.);}`, { t: { value: null }, d: { value: new T3.Vector2() } });
  const comp = mk(`varying vec2 vUv;uniform sampler2D t,b1,b2;uniform float uExp,uBloom,uCA,uGrain,uVig,uFade,uFlash,uTime;uniform vec2 uRes;
    float hh(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
    vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
    void main(){vec2 o=(vUv-.5)*uCA;vec3 c=vec3(texture2D(t,vUv+o).r,texture2D(t,vUv).g,texture2D(t,vUv-o).b);
     c+=(texture2D(b1,vUv).rgb*.7+texture2D(b2,vUv).rgb*1.1)*uBloom;c=aces(c*uExp);c=pow(c,vec3(1./2.2));
     vec2 q=(vUv-.5)*vec2(uRes.x/uRes.y,1.);c*=1.-uVig*smoothstep(.45,1.25,length(q));
     float g=hh(vUv*uRes+fract(uTime*7.)*91.)-.5;c+=g*uGrain*smoothstep(.02,.3,max(c.r,max(c.g,c.b)));c=mix(c,vec3(1.,.98,.94),uFlash);c*=1.-uFade;gl_FragColor=vec4(c,1.);}`,
    { t: { value: null }, b1: { value: null }, b2: { value: null }, uExp: { value: 1 }, uBloom: { value: .8 }, uCA: { value: .0012 }, uGrain: { value: .035 }, uVig: { value: .55 }, uFade: { value: 1 }, uFlash: { value: 0 }, uTime: { value: 0 }, uRes: { value: new T3.Vector2(1, 1) } });
  let W = 4, H = 4;
  const pass = (m, tgt) => { quad.material = m; R.setRenderTarget(tgt); R.render(fsS, fsC); };
  return {
    u: comp.uniforms,
    resize(w, h) { W = w; H = h; main.setSize(w, h); a1.setSize(w >> 1, h >> 1); b1.setSize(w >> 1, h >> 1); a2.setSize(w >> 3, h >> 3); b2.setSize(w >> 3, h >> 3); comp.uniforms.uRes.value.set(w, h); },
    render() {
      R.setRenderTarget(main); R.clear(); R.render(scene, camera);
      bright.uniforms.t.value = main.texture; pass(bright, a1);
      for (const [A, B, s] of [[a1, b1, 2], [a2, b2, 8]]) {
        if (A === a2) { blur.uniforms.t.value = a1.texture; blur.uniforms.d.value.set(0, 0); pass(blur, a2); }
        for (let k = 0; k < 2; k++) {
          blur.uniforms.t.value = A.texture; blur.uniforms.d.value.set((1 + k) / (W / s), 0); pass(blur, B);
          blur.uniforms.t.value = B.texture; blur.uniforms.d.value.set(0, (1 + k) / (H / s)); pass(blur, A);
        }
      }
      comp.uniforms.t.value = main.texture; comp.uniforms.b1.value = a1.texture; comp.uniforms.b2.value = a2.texture; pass(comp, null);
    }
  };
}

/* ---------- per-scene direction: mode, camera, background, uniforms, labels ---------- */
const C = (h, k = 1) => { const n = parseInt(h.slice(1), 16); return [(n >> 16) / 255 * k, (n >> 8 & 255) / 255 * k, (n & 255) / 255 * k]; };
const VOIDC = C('#0B0E13', .1), TEAL = C('#0E7C8C', .62), AMBER = C('#D9A441'), MAG = C('#E07A6F');
const lerp3 = (a, b, e) => a.map((v, i) => v + (b[i] - v) * e);
const keyed = (keys, t) => { if (t <= keys[0][0]) return keys[0][1]; for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) { const [t0, v0] = keys[i - 1], [t1, v1] = keys[i]; const e = sstep(0, 1, (t - t0) / (t1 - t0)); return lerp(v0, v1, e); } return keys[keys.length - 1][1]; };
const orbit = (r, yaw, pitch, tx = 0, ty = 0, tz = 0) => [tx + Math.sin(yaw) * Math.cos(pitch) * r, ty + Math.sin(pitch) * r, tz + Math.cos(yaw) * Math.cos(pitch) * r, tx, ty, tz];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const ringAt = (yf, r = 160) => { const m = Math.floor(Math.min(yf, .99999) * 12), f = Math.min(yf, .99999) * 12 - m, a = (m + .05 + .9 * f) / 12 * Math.PI * 2; return [Math.sin(a) * r, 0, -Math.cos(a) * r]; };
const DIR = {
  open: { mode: 0, cam: (f, t) => [Math.sin(t * .05) * 60, 90 - f * 40, 900 - f * 520, 0, -40, -900], bg: () => ({ c2: TEAL, neb: .5 }) },
  cold: {
    mode: 1, u: (f, t, k) => ({ X: k.bang, Y: k.seed }),
    cam: (f, t, k) => { const d = t - k.bang; return d < 0 ? [0, 0, 70 + 50 * clamp(-d / k.bang), 0, 0, 0] : orbit(70 + d * 70, d * .05, .08); },
    bg: (f, t, k) => { const d = t - k.bang; return { c1: d < 0 ? [0, 0, 0] : lerp3(VOIDC, [0, 0, 0], Math.exp(-d * .3)), c2: TEAL, neb: d > 0 ? .15 * clamp(d / 4) : 0, gc: C('#FFE2B0'), glow: d > 0 ? 1.1 * Math.exp(-d * 1.1) + .12 : 0, gr: .2 + clamp(d / 3) * .5 }; },
    fx: (f, t, k) => { const d = t - k.bang; return { exp: d > 0 ? .28 + .72 * sstep(.3, 6, d) : 1, flash: d > 0 ? Math.exp(-d * 6) * .55 : 0, shake: d > 0 ? Math.exp(-d * 1.2) * 6 : 0 }; }
  },
  calendar: {
    mode: 2, u: (f, t, k) => ({ X: keyed(k.keys, t) }),
    cam: (f, t, k) => { const z = sstep(k.zoom - 1, k.zoom + 4, t); const m = ringAt(.997); const a = orbit(360, -.5 + t * .012, .62); return [lerp(a[0], m[0] + 70, z), lerp(a[1], 46, z), lerp(a[2], m[2] + 95, z), lerp(0, m[0], z), 0, lerp(0, m[2], z)]; },
    bg: () => ({ c2: TEAL, neb: .35 }),
    labels: k => [...MONTHS.map((m, i) => ({ p: ringAt((i + .5) / 12, 192), t: m, cls: 'mo' })),
      { p: ringAt(0, 120), t: 'Big Bang<b>Jan 1</b>', on: x => x.X >= 0 && x.T > k.keys[1][0] },
      { p: ringAt(.03, 122), t: 'First stars<b>Jan</b>', on: x => x.X >= .025 },
      { p: ringAt(.67, 122), t: 'Sun and Earth<b>end of Aug</b>', on: x => x.X >= .66 },
      { p: ringAt(.9945, 125).map((v, i) => v + [-8, 10, 6][i]), t: 'Dinosaurs end<b>Dec 30</b>', on: x => x.X >= .994 },
      { p: ringAt(.99998, 132).map((v, i) => v + [6, -10, 8][i]), t: 'Humans<b>11:48 PM, Dec 31</b>', on: x => x.X >= .99997 }]
  },
  question: {
    mode: 3, u: (f, t, k) => { const rw = sstep(k.rewind, k.rewind + 7, t); return { X: lerp(1 + .14 * Math.min(t, k.rewind), .01, rw), Y: rw }; },
    cam: (f, t, k) => { const rw = sstep(k.rewind - 1, k.rewind + 4, t); const a = [Math.sin(t * .04) * 8, 0, 0, Math.sin(t * .03) * 300, Math.sin(t * .02) * 60, -500]; const b = orbit(620, t * .05, .25); return a.map((v, i) => lerp(v, b[i], rw)); },
    bg: () => ({ c2: TEAL, neb: .3 }),
    labels: k => [{ s: [.5, .2], t: 'Henrietta Leavitt<b>1912 · a ruler for distance</b>', on: x => x.T > k.leav && x.T < k.sli - .3 },
      { s: [.5, .2], t: 'Vesto Slipher<b>1912 to 1917 · galaxies racing away</b>', on: x => x.T > k.sli && x.T < k.lem - .3 },
      { s: [.5, .2], t: 'Georges Lemaître<b>1927 · space is expanding</b>', on: x => x.T > k.lem && x.T < k.hub - .3 },
      { s: [.5, .2], t: 'Edwin Hubble<b>1929 · farther away, faster away</b>', on: x => x.T > k.hub && x.T < k.rewind },
      { s: [.5, .2], t: 'Run it backwards', on: x => x.T > k.rewind + .5 }]
  },
  evidence: {
    mode: 4, u: (f, t, k) => ({ X: sstep(k.b1 - 1.2, k.b1 + 1.4, t) + sstep(k.b2 - 1.2, k.b2 + 1.4, t), Y: sstep(k.s0, k.s1, t) }),
    cam: (f, t, k) => { const b = sstep(k.b1 - 1, k.b1 + 2, t) - sstep(k.b2 - 1, k.b2 + 2, t); const o = orbit(560, Math.sin(t * .05) * .25, .05); const yaw = t * .06; return [o[0] * (1 - b), o[1], o[2] * (1 - b) + 0, lerp(0, Math.sin(yaw) * 900, b), 0, lerp(0, -Math.cos(yaw) * 900, b)]; },
    bg: () => ({ c2: TEAL, neb: .25 }),
    labels: k => [{ s: [.5, .22], t: 'Receipt one<b>Redshift</b>', on: x => x.T > k.s0 && x.T < k.b1 - 1 },
      { s: [.5, .22], t: 'Receipt two<b>The afterglow, 2.725 K</b>', on: x => x.T > k.b1 + 1 && x.T < k.b2 - 1 },
      { p: [-120, 150, 0], t: 'Hydrogen<b>about 75%</b>', on: x => x.T > k.b2 + 1.2 }, { p: [175, 105, 0], t: 'Helium<b>about 25%</b>', on: x => x.T > k.b2 + 1.6 }]
  },
  theories: {
    mode: 5, u: (f, t, k) => ({ X: sstep(k.fail, k.fail + 4, t) }),
    cam: (f, t) => [Math.sin(t * .05) * 80, 40, 620 - t * 3, 0, 0, 0],
    bg: (f, t, k) => ({ c2: TEAL, neb: .25, gc: C('#D9A441', .5), glow: sstep(k.fail, k.fail + 4, t) * .35, gp: [.7, .5], gr: .35 }),
    labels: k => [{ p: [-200, 160, 0], t: 'Steady State<b>no beginning</b>', on: x => x.T > 1.5 }, { p: [200, 160, 0], t: 'Big Bang<b>Hoyle, 1949</b>', on: x => x.T > k.name }, { s: [.5, .2], t: 'α β γ<b>Alpher · Bethe · Gamow, 1 April 1948</b>', on: x => x.T > k.abg - .4 && x.T < k.fail - .3 }, { s: [.5, .2], t: '1965: the afterglow is found', on: x => x.T > k.fail + .5 }]
  },
  loaf: {
    mode: 6, u: f => ({ X: 1 + 1.7 * sstep(.12, .95, f) }),
    cam: (f, t) => { const a = 1 + 1.7 * sstep(.12, .95, f), n = [62 * a, 0, 62 * a]; return [n[0] + 8, n[1] + 10, n[2] + 30, n[0] + Math.sin(t * .09) * 300, Math.sin(t * .05) * 40, n[2] - Math.cos(t * .09) * 300]; },
    bg: () => ({ c2: AMBER, neb: .18 }),
    labels: () => [{ s: [.5, .2], t: 'No center. No edge.', on: x => x.F > .72 }]
  },
  moments: {
    mode: 7, u: (f, t, k) => ({ X: f, Y: sstep(k.bind, k.bind + 3, t) }),
    cam: (f, t) => orbit(520 - f * 330, t * .04, .2 + Math.sin(t * .05) * .1),
    bg: (f) => ({ c2: AMBER, neb: .3 * (1 - f), gc: C('#FFD7A0'), glow: .6 * (1 - f), gr: .6 }),
    labels: k => [{ s: [.5, .2], t: '10<sup>-43</sup> s<b>forces may be one</b>', on: x => x.T > 4 && x.T < k.bind - 6 }, { s: [.5, .2], t: 'One millionth of a second<b>quarks bind in threes</b>', on: x => x.T > k.bind && x.T < k.soup }, { s: [.5, .2], t: 'One second<b>ten billion degrees</b>', on: x => x.T > k.soup && x.T < k.nuc }, { s: [.5, .2], t: 'Three minutes<b>the first nuclei</b>', on: x => x.T > k.nuc }]
  },
  inflation: {
    mode: 8, u: (f, t, k) => ({ X: k.boom }),
    cam: (f, t, k) => { const e = sstep(k.boom, k.boom + 1.5, t); return [0, 0, lerp(30, 6, e), Math.sin(t * .05) * 40 * e, 0, -200]; },
    bg: (f, t, k) => ({ c2: TEAL, neb: .2 * sstep(k.boom, k.boom + 3, t), gc: C('#BFE9FF'), glow: t < k.boom ? .4 : 2.5 * Math.exp(-(t - k.boom) * 1.4), gr: .25 }),
    fx: (f, t, k) => { const d = t - k.boom; return { flash: d > 0 ? Math.exp(-d * 5) * .55 : 0, shake: d > 0 ? Math.exp(-d * 1.5) * 3 : 0 }; },
    labels: k => [{ s: [.5, .2], t: '× 10<sup>26</sup><b>in a blink</b>', on: x => x.T > k.boom + 2 && x.T < k.boom + 12 }]
  },
  matter: {
    mode: 9, u: (f, t, k) => ({ X: k.ann }),
    cam: (f, t, k) => { const g = sstep(k.ann + 9, k.ann + 20, t); return orbit(lerp(620, 300, g), t * .03, lerp(.12, .5, g)); },
    bg: (f, t, k) => { const d = t - k.ann; return { c2: MAG, neb: .2 * (d < 0 ? 1 : Math.exp(-d * .3)), gc: C('#FFFFFF'), glow: d > 0 && d < 7 ? .35 * Math.sin(Math.PI * d / 7) : 0, gr: .7 }; },
    fx: (f, t, k) => { const d = t - k.ann; return { flash: d > 0 ? Math.exp(-d * 3) * .35 : 0, shake: d > 0 && d < 6 ? 1.5 : 0 }; },
    labels: k => [{ s: [.5, .2], t: 'Matter<b>cyan</b> Antimatter<b>magenta</b>', on: x => x.T > 2 && x.T < k.ann - .5 }, { s: [.5, .2], t: 'One in a billion<b>left over</b>', on: x => x.T > k.ann + 6 && x.T < k.you + 6 }]
  },
  forge: {
    mode: 10, u: (f, t, k) => ({ X: k.fuse, Y: k.stop }),
    cam: (f, t) => orbit(560 - f * 220, t * .05, .18),
    bg: (f, t, k) => { const c = sstep(k.stop, k.stop + 6, t); return { c2: AMBER, neb: .22 * (1 - c), gc: C('#D9A441'), glow: .32 * (1 - c), gr: .5 }; },
    labels: k => [{ s: [.5, .2], t: 'Hydrogen<b>about 75%</b>  Helium<b>about 25%</b>  Lithium<b>a trace</b>', on: x => x.T > k.mix + .5 }]
  },
  fog: {
    mode: 12, u: (f, t, k) => ({ X: k.lift }), fx: (f, t, k) => ({ exp: .75 + .25 * sstep(k.lift - .5, k.lift + 2.5, t) }), cam: (f, t) => [Math.sin(t * .03) * 10, 0, 0, Math.sin(t * .05) * 300, Math.sin(t * .04) * 80, -500],
    bg: (f, t, k) => { const e = sstep(k.lift, k.lift + 4, t); return { c1: C('#D9A441', .035 * (1 - e)), gc: C('#D9A441'), glow: .14 * (1 - e), gr: .6 }; },
    labels: k => [{ s: [.5, .2], t: '380,000 years<b>the fog lifts</b>', on: x => x.T > k.lift + 1 }]
  },
  next: { mode: 13, cam: (f, t) => orbit(560 - f * 80, t * .04, .2), bg: () => ({ c2: TEAL, neb: .4 }) }
};

/* ---------- HTML world labels ---------- */
const LBOX = $('#labels'); let LBL = [], LSCENE = -1;
function buildLabels(si) {
  LBOX.textContent = ''; LBL = []; LSCENE = si; const s = SC[si], d = DIR[s.id];
  if (!d.labels) return;
  for (const L of d.labels(s.k)) { const el = document.createElement('div'); el.className = 'wl' + (L.cls ? ' ' + L.cls : '') + (L.s ? ' scr' : ''); el.innerHTML = L.t; LBOX.appendChild(el); LBL.push({ ...L, el }); }
}
const V3 = T3 ? new T3.Vector3() : null;
const HUDEL = ['#clock', '#hud .tools', '#line'].map(q => document.querySelector(q)).filter(Boolean);
function hudRects() { // the HUD blocks every pop-up must stay off: chapter title and subtitle, tools, caption line
  const out = [];
  for (const e of HUDEL) { if (!e.textContent.trim() && e.id) continue; const r = e.getBoundingClientRect(); if (r.width > 0 && r.height > 0) out.push({ x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width + 16, h: r.height + 12, hud: 1, top: r.top, bot: r.bottom }); }
  return out;
}
let HUDR = [];
function placeLabels(x) {
  const w = innerWidth, h = innerHeight;
  for (const L of LBL) {
    const on = !L.on || L.on(x); L.vis = on;
    if (L.p) { V3.set(L.p[0], L.p[1], L.p[2]).project(camera); L.vis = on && V3.z < 1 && Math.abs(V3.x) < 1.1 && Math.abs(V3.y) < 1.1; L.x = (V3.x + 1) / 2 * w; L.y = (1 - V3.y) / 2 * h; }
    else { L.x = L.s[0] * w; L.y = L.s[1] * h; }
    if (!L.s) L.y = Math.min(L.y, h * .62); // the caption band stays clear
  }
  // keep labels apart and off the side cards: the cards hold fixed spots, so a label slides inward off a card,
  // then screen labels go first, world labels next, month ticks last; a label that would need a big shove hides
  const rank = L => L.s ? 0 : L.cls === 'mo' ? 2 : 1, placed = HUDR.concat(HS.filter(H => H.vis && H.w).map(H => ({ x: H.cx, y: H.cy, w: H.w + 12, h: H.h + 8, card: H.side ? 1 : -1 })));
  for (const L of LBL.filter(L => L.vis).sort((a, b) => rank(a) - rank(b))) {
    if (!L.w) { L.w = L.el.offsetWidth || 80; L.h = L.el.offsetHeight || 16; }
    let y = L.y, hit;
    let x = L.x;
    for (let i = 0; i < 8; i++) { hit = placed.find(P => Math.abs(P.x - x) < (P.w + L.w) / 2 + 8 && Math.abs(P.y - y) < (P.h + L.h) / 2 + 4); if (!hit) break;
      const nx = hit.card && L.cls !== 'mo' ? hit.x - hit.card * ((hit.w + L.w) / 2 + 8) : null; // off a card sideways when it fits, else below
      if (nx != null && nx - L.w / 2 >= 4 && nx + L.w / 2 <= w - 4) x = nx; else y = hit.y + (hit.h + L.h) / 2 + 5; }
    // a name caption may drop well below the chapter title rather than vanish; anything else only nudges
    if (hit || y - L.y > (L.s ? h * .3 : 48) || y + L.h / 2 > h * .66 || Math.abs(x - L.x) > w * .3 || x - L.w / 2 < 4 || x + L.w / 2 > w - 4) { L.vis = false; continue; }
    L.x = x; L.y = y; placed.push(L);
  }
  for (const L of LBL) { if (L.vis) L.el.style.transform = `translate(${L.x.toFixed(1)}px,${L.y.toFixed(1)}px) translate(-50%,-50%)`; L.el.classList.toggle('on', !!L.vis); }
}

/* ---------- frame ---------- */
const WIDE = 2.6, WIDE_SKIP = new Set(['cold']); // how far out each scene starts (the black cold open stays as it is)
const EXPO = { calendar: .7, forge: .38, evidence: .45, fog: .42, loaf: .75, open: .85, next: .6 }; // dense scenes: fewer photons each, so they stay crisp, not milky
let BG = { c1: VOIDC, c2: TEAL, neb: .3, gc: [0, 0, 0], glow: 0, gr: .3, gp: [.5, .5] };
function setBG(o) { const b = { c1: VOIDC, c2: TEAL, neb: 0, gc: [0, 0, 0], glow: 0, gr: .3, gp: [.5, .5], ...o }; BGU.uC1.value.setRGB(...b.c1); BGU.uC2.value.setRGB(...b.c2); BGU.uGC.value.setRGB(...b.gc); BGU.uNeb.value = b.neb * .7; BGU.uGlow.value = b.glow; BGU.uGR.value = b.gr; BGU.uGP.value.set(b.gp[0], 1 - b.gp[1]); }
let COVER = true, WALL = 0; const ORB = { yaw: 0, pitch: 0, zoom: 1 };
function frame(t, wall) {
  if (!GLOK) return;
  let s, si, ts, f, d, k, fade = 0;
  if (COVER) { si = 1; s = SC[1]; d = DIR.cold; k = s.k; ts = k.bang + 2.4 + (Math.sin(wall * .07) * .5 + .5) * 1.4; f = ts / s.dur; }
  else { si = sceneAt(t); s = SC[si]; d = DIR[s.id]; k = s.k; ts = clamp(t - s.t0, 0, s.dur); f = ts / s.dur;
    fade = Math.max(1 - sstep(0, .9, ts), sstep(s.dur - .7, s.dur, ts) * .9); if (si === 0) fade = 1 - sstep(0, 2.2, ts); if (si === SC.length - 1) fade = Math.max(fade, sstep(s.dur - 3, s.dur, ts)); }
  const u = d.u ? d.u(f, ts, k) : {};
  PU.uMode.value = d.mode; PU.uT.value = ts; PU.uF.value = f; PU.uX.value = u.X || 0; PU.uY.value = u.Y || 0; PU.uTime.value = wall;
  PU.uA.value = (MOBILE ? 1.1 : 1) * (EXPO[s.id] || 1);
  const cp = d.cam(f, ts, k), fx = d.fx ? d.fx(f, ts, k) : {}; const sh = (REDUCED ? 0 : 1) * (fx.shake || 0);
  { // explore: the viewer's own orbit around the shot's target, added on top of the direction
    let vx = cp[0] - cp[3], vy = cp[1] - cp[4], vz = cp[2] - cp[5]; const r = Math.hypot(vx, vy, vz) || 1;
    if (!COVER && !WIDE_SKIP.has(s.id)) { const wo = 1 + (WIDE - 1) * (1 - sstep(0, REDUCED ? 1.5 : 5, ts)); vx *= wo; vy *= wo; vz *= wo; } // every scene opens wide on the whole picture, then eases into its own moves
    if (ORB.yaw || ORB.pitch || ORB.zoom !== 1) {
      const rr = Math.hypot(vx, vy, vz) || r, cy = Math.cos(ORB.yaw), syw = Math.sin(ORB.yaw); [vx, vz] = [vx * cy - vz * syw, vx * syw + vz * cy];
      const h = Math.hypot(vx, vz), el = clamp(Math.atan2(vy, h) + ORB.pitch, -1.45, 1.45), hr = Math.cos(el) * rr / (h || 1);
      vx *= hr; vz *= hr; vy = Math.sin(el) * rr; vx *= ORB.zoom; vy *= ORB.zoom; vz *= ORB.zoom;
    }
    let px = cp[3] + vx, py = cp[4] + vy, pz = cp[5] + vz, tx = cp[3], ty = cp[4], tz = cp[5];
    if (FOCUS.k > .001 && FOCUS.p && !COVER) { // fly toward the hotspot the viewer opened
      const [fx0, fy0, fz0] = FOCUS.p, e = FOCUS.k * FOCUS.k * (3 - 2 * FOCUS.k); let dx = px - fx0, dy = py - fy0, dz = pz - fz0; const dd = Math.hypot(dx, dy, dz) || 1, want = clamp(dd * .5, 60, 260);
      dx = fx0 + dx / dd * want; dy = fy0 + dy / dd * want; dz = fz0 + dz / dd * want;
      px = lerp(px, dx, e); py = lerp(py, dy, e); pz = lerp(pz, dz, e); tx = lerp(tx, fx0, e); ty = lerp(ty, fy0, e); tz = lerp(tz, fz0, e);
    }
    camera.position.set(px + Math.sin(wall * 37) * sh, py + Math.sin(wall * 41 + 1) * sh, pz);
    camera.lookAt(tx, ty, tz);
  }
  camera.updateMatrixWorld();
  PU.uCam.value.copy(camera.position);
  setBG(d.bg ? d.bg(f, ts, k) : {}); BGU.uTime.value = wall;
  Post.u.uExp.value = (COVER ? .9 : 1) * (fx.exp || 1); Post.u.uFade.value = COVER ? 0 : fade; Post.u.uFlash.value = (fx.flash || 0) * (REDUCED ? 0 : 1); Post.u.uTime.value = wall;
  Post.render(); tvStatic(COVER ? -1 : s.id === 'open' ? ts : -1, playing);
  if (si !== LSCENE || (COVER && LSCENE !== -2)) { if (COVER) { LBOX.textContent = ''; LBL = []; LSCENE = -2; HBOX.textContent = ''; HS = []; HSCENE = -2; } else { buildLabels(si); buildHot(si); } }
  if (!COVER) { placeHot({ X: u.X || 0, T: ts, F: f }); placeLabels({ X: u.X || 0, T: ts, F: f }); } // cards first: labels move around them
}
const TV = $('#tv'), TVX = TV && TV.getContext && TV.getContext('2d'); let TVA = -1, TVI = null;
function tvStatic(ts, live) { // the opening hiss: about one percent of it is the afterglow
  if (!TVX) return; const a = ts < 0 ? 0 : .32 * (1 - sstep(4, 7.5, ts)); if (a !== TVA) { TV.style.opacity = a.toFixed(3); TVA = a; } if (a <= 0) return;
  if (!TVI) TVI = TVX.createImageData(TV.width, TV.height); if ((REDUCED || !live) && TVI.done) return; const p = TVI.data;
  for (let i = 0; i < p.length; i += 4) { const v = Math.random() * 255 | 0; p[i] = p[i + 1] = p[i + 2] = v; p[i + 3] = 255; } TVX.putImageData(TVI, 0, 0); TVI.done = true; }
function resize() {
  LBL.forEach(L => L.w = 0);
  if (!GLOK) return; const pr = Math.min(devicePixelRatio || 1, MOBILE ? 1.5 : 1.75), w = innerWidth, h = innerHeight;
  R.setPixelRatio(pr); R.setSize(w, h, false); camera.aspect = w / h; camera.fov = w / h < .8 ? 72 : 55; camera.updateProjectionMatrix();
  const W = Math.max(2, Math.floor(w * pr)), H = Math.max(2, Math.floor(h * pr)); Post.resize(W, H);
  PU.uPix.value = H / (2 * Math.tan(camera.fov * Math.PI / 360)); BGU.uAsp.value = w / h;
}
addEventListener('resize', resize);

/* ---------- score (Web Audio) ---------- */
const SND = { music: true, voice: true, ac: null, master: null, pad: [], drone: [], padG: null, droneG: null, sparkG: null, lastChord: -1, lastT: 0 };
const MOOD = { open: [.5, .6, .5], cold: [.15, .9, 0], calendar: [.6, .4, .5], question: [.6, .5, .4], evidence: [.55, .4, .3], theories: [.5, .5, .2], loaf: [.6, .3, .4], moments: [.5, .9, .1], inflation: [.7, 1, .2], matter: [.5, .8, .3], forge: [.6, .8, .2], fog: [.4, .7, .1], next: [.6, .5, .5] };
const CHORDS = [[110, 164.81, 220, 261.63], [87.31, 130.81, 174.61, 220], [130.81, 196, 261.63, 329.63], [82.41, 123.47, 164.81, 246.94]];
function audioInit() {
  if (SND.ac) return; const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return; const ac = SND.ac = new AC();
  const master = SND.master = ac.createGain(); master.gain.value = 0; master.connect(ac.destination);
  const len = ac.sampleRate * 4, ir = ac.createBuffer(2, len, ac.sampleRate); for (let c = 0; c < 2; c++) { const dd = ir.getChannelData(c); for (let i = 0; i < len; i++) dd[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.6); }
  const verb = SND.verb = ac.createConvolver(); verb.buffer = ir; const wet = ac.createGain(); wet.gain.value = .55; verb.connect(wet); wet.connect(master);
  const lp = SND.lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1400; lp.Q.value = .4; lp.connect(master); lp.connect(verb);
  SND.padG = ac.createGain(); SND.padG.gain.value = 0; SND.padG.connect(lp);
  for (let i = 0; i < 8; i++) { const o = ac.createOscillator(); o.type = i % 2 ? 'triangle' : 'sine'; o.frequency.value = CHORDS[0][i >> 1]; o.detune.value = i % 2 ? 7 : -7; const g = ac.createGain(); g.gain.value = .05; o.connect(g); g.connect(SND.padG); o.start(); SND.pad.push(o); }
  SND.droneG = ac.createGain(); SND.droneG.gain.value = 0; const dl = ac.createBiquadFilter(); dl.type = 'lowpass'; dl.frequency.value = 180; SND.droneG.connect(dl); dl.connect(master);
  for (const [fq, ty] of [[55, 'sawtooth'], [55.4, 'sawtooth'], [27.5, 'sine']]) { const o = ac.createOscillator(); o.type = ty; o.frequency.value = fq; const g = ac.createGain(); g.gain.value = ty === 'sine' ? .5 : .12; o.connect(g); g.connect(SND.droneG); o.start(); SND.drone.push(o); }
  SND.sparkG = ac.createGain(); SND.sparkG.gain.value = 0; SND.sparkG.connect(verb);
}
function hit(str = 1) {
  const ac = SND.ac; if (!ac || !SND.music) return; const t = ac.currentTime;
  const o = ac.createOscillator(), g = ac.createGain(); o.type = 'sine'; o.frequency.setValueAtTime(90, t); o.frequency.exponentialRampToValueAtTime(30, t + 1.6);
  g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.9 * str, t + .03); g.gain.exponentialRampToValueAtTime(.0001, t + 3.2); o.connect(g); g.connect(SND.master); o.start(t); o.stop(t + 3.3);
  const n = ac.createBufferSource(), b = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), dd = b.getChannelData(0); for (let i = 0; i < dd.length; i++) dd[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / dd.length, 4);
  n.buffer = b; const ng = ac.createGain(); ng.gain.value = .35 * str; const bp = ac.createBiquadFilter(); bp.type = 'lowpass'; bp.frequency.value = 900; n.connect(bp); bp.connect(ng); ng.connect(SND.verb); ng.connect(SND.master); n.start(t);
}
function sparkle() {
  const ac = SND.ac; if (!ac) return; const t = ac.currentTime, ch = CHORDS[Math.max(0, SND.lastChord)], fq = ch[(Math.random() * 4) | 0] * (Math.random() < .5 ? 4 : 8);
  const o = ac.createOscillator(), g = ac.createGain(); o.type = 'sine'; o.frequency.value = fq; g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.045, t + .02); g.gain.exponentialRampToValueAtTime(.0001, t + 2.5); o.connect(g); g.connect(SND.sparkG); o.start(t); o.stop(t + 2.6);
}
const byId = id => SC.find(x => x.id === id);
const CUES = [['cold', 'bang', 1.2], ['inflation', 'boom', .9], ['matter', 'ann', .55], ['forge', 'fuse', .5], ['next', .3, .5]] // [scene, key time or seconds, strength]; a scene this film lacks is skipped
  .flatMap(([id, at, str]) => { const s = byId(id), x = s && (typeof at === 'number' ? at : s.k[at]); return x === undefined ? [] : [[s.t0 + x, str]]; });
function audioFrame(t, playing) {
  if (!SND.ac) return; const ac = SND.ac, now = ac.currentTime, s = SC[sceneAt(t)], m = MOOD[s.id] || [.5, .5, .3];
  const on = playing && SND.music ? 1 : 0, fd = Math.min(1, t / 3, (TOTAL - t) / 4), duck = vo && !vo.paused ? .62 : 1;
  SND.master.gain.setTargetAtTime(on * .55 * duck * Math.max(0, fd), now, .4); SND.padG.gain.setTargetAtTime(m[0], now, 1.5); SND.droneG.gain.setTargetAtTime(m[1] * .5, now, 1.5); SND.sparkG.gain.setTargetAtTime(m[2], now, 1);
  const c = Math.floor(t / 9) % CHORDS.length;
  if (c !== SND.lastChord) { SND.lastChord = c; CHORDS[c].forEach((fq, i) => { SND.pad[i * 2].frequency.setTargetAtTime(fq, now, 1.2); SND.pad[i * 2 + 1].frequency.setTargetAtTime(fq * (i === 3 ? 2 : 1), now, 1.2); }); SND.lp.frequency.setTargetAtTime(900 + m[0] * 1400, now, 2); }
  if (playing && SND.music) { for (const [ct, str] of CUES) if (SND.lastT < ct && t >= ct) hit(str); if (Math.random() < m[2] * .025) sparkle(); }
  SND.lastT = t;
}

/* ---------- narration: recorded per scene, kept in step with the film clock ---------- */
const BLOBS = {}; const vo = new Audio(); vo.preload = 'auto'; let voScene = -1;
function voFrame(t, playing) {
  const si = sceneAt(t), s = SC[si], off = t - s.t0 - 1.0;
  const src = BLOBS[si] || s.file;
  if (voScene !== si) { voScene = si; vo.pause(); vo.src = src; }
  const want = playing && SND.voice && off >= 0 && off < s.len;
  if (!want) { if (!vo.paused) vo.pause(); return; }
  if (vo.readyState >= 1 && Math.abs(vo.currentTime - off) > .35) { try { vo.currentTime = off; } catch (e) { } }
  if (vo.paused) vo.play().catch(() => { });
}

/* ---------- captions, HUD, controls ---------- */
const line = $('#line'), small = $('#small'), ticks = $('#ticks'), hudEl = $('#hud');
let capKey = '', words = [];
function caption(t) {
  const si = sceneAt(t), s = SC[si]; let c = null;
  for (const x of s.caps) if (t - s.t0 >= x[0] - .15 && t - s.t0 < x[1] + .7) c = x;
  const key = c ? si + ':' + c[0] : '';
  if (key !== capKey) {
    capKey = key; line.classList.remove('out'); line.textContent = ''; words = [];
    if (c) for (const w of c[2].split(/\s+/)) { const sp = document.createElement('span'); sp.className = 'w'; sp.textContent = w + ' '; line.appendChild(sp); words.push(sp); }
  }
  if (c) { const k = clamp((t - s.t0 - c[0]) / Math.max(.3, c[1] - c[0])); const n = Math.ceil(k * words.length * 1.08 + .5); words.forEach((w, i) => w.classList.toggle('on', i < n)); line.classList.toggle('out', t - s.t0 > c[1] + .45); }
}
SC.forEach((s, i) => { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', (s.card ? s.card.title : s.title)); b.addEventListener('click', e => { e.stopPropagation(); seek(s.t0 + .01); if (e.detail) $('#pp').focus({ preventScroll: true }); }); ticks.appendChild(b); });
const fmt = x => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, '0')}`;
let lastSi = -1;
function hud(t) {
  const si = sceneAt(t), s = SC[si];
  if (si !== lastSi) {
    lastSi = si; [...ticks.children].forEach((b, i) => { b.classList.toggle('cur', i === si); b.classList.toggle('done', i < si); });
    $('#ch').textContent = s.card ? s.card.kicker : `Chapter ${String(s.n || si).padStart(2, '0')}`;
    $('#ttl').textContent = s.card ? s.card.title : s.title; $('#sub').textContent = s.card ? s.card.sub : (s.date + (s.hud ? '  ·  ' + s.hud : ''));
    $('#clock').classList.remove('in'); void $('#clock').offsetWidth; $('#clock').classList.add('in');
    $('#back').disabled = si === 0;
  }
  $('#tm').textContent = fmt(t) + ' / ' + fmt(TOTAL); $('#pf').style.transform = `scaleX(${(t / TOTAL).toFixed(4)})`;
}
let n = 0; for (const s of SC) if (!s.card) s.n = ++n;

let t = 0, playing = false, last = performance.now(), started = false;
function setPlay(p) {
  playing = p; if (p && t >= TOTAL - .05) seek(0);
  if (p) { $('#end').classList.remove('on'); if (info.classList.contains('open')) { info.classList.remove('open'); info.setAttribute('aria-hidden', 'true'); FOCUS.on = false; if (info.contains(document.activeElement)) $('#pp').focus({ preventScroll: true }); } }
  if (p) { audioInit(); if (SND.ac && SND.ac.state !== 'running') SND.ac.resume(); }
  else { vo.pause(); if (SND.master) SND.master.gain.setTargetAtTime(0, SND.ac.currentTime, .1); }
  document.body.classList.toggle('paused', !p); $('#small').textContent = p ? '' : (MOBILE ? 'Paused · double tap to play · drag to look, pinch to zoom' : 'Paused · double click to play · drag to look, scroll to zoom'); $('#pp').setAttribute('aria-label', p ? 'Pause' : 'Play'); $('#pp').classList.toggle('on', p); wake();
}
function seek(x) { closeInfo(false); t = clamp(x, 0, TOTAL - .01); SND.lastT = t; capKey = '!'; vo.pause(); voScene = -1; }
const go = dir => { const si = sceneAt(t); const tgt = dir > 0 ? Math.min(SC.length - 1, si + 1) : (t - SC[si].t0 > 3 ? si : Math.max(0, si - 1)); seek(SC[tgt].t0 + .01); if (!playing) setPlay(true); };
$('#back').addEventListener('click', e => { e.stopPropagation(); go(-1); });
$('#fwd').addEventListener('click', e => { e.stopPropagation(); go(1); });
$('#pp').addEventListener('click', e => { e.stopPropagation(); setPlay(!playing); });
$('#mute').addEventListener('click', e => { e.stopPropagation(); SND.music = !SND.music; $('#mute').classList.toggle('off', !SND.music); });
$('#vob').addEventListener('click', e => { e.stopPropagation(); SND.voice = !SND.voice; $('#vob').classList.toggle('off', !SND.voice); if (!SND.voice) vo.pause(); });
$('#ccb').addEventListener('click', e => { e.stopPropagation(); document.body.classList.toggle('nocc'); $('#ccb').classList.toggle('off'); });
$('#fsb').addEventListener('click', e => { e.stopPropagation(); const d = document; if (d.fullscreenElement) d.exitFullscreen(); else (d.documentElement.requestFullscreen ? d.documentElement.requestFullscreen() : Promise.reject()).catch(() => { }); });
$('#bar').addEventListener('click', e => { e.stopPropagation(); const r = e.currentTarget.getBoundingClientRect(); seek(TOTAL * clamp((e.clientX - r.left) / r.width)); });
const menu = $('#menu');
{ const cl = $('#chap'), sc = $('#script');
  SC.forEach((s, i) => {
    const b = document.createElement('button'); b.type = 'button'; b.dataset.t = s.t0;
    b.innerHTML = `<span class="cn">${s.card ? '·' : String(s.n).padStart(2, '0')}</span><span class="ct">${s.card ? s.card.title : s.title}</span><span class="cd">${s.card ? '' : s.date}</span><span class="cm">${fmt(s.t0)}</span>`;
    cl.appendChild(b);
    const h = document.createElement('h4'); h.textContent = s.card ? s.card.title : s.title; sc.appendChild(h);
    const p = document.createElement('p'); p.textContent = s.caps.map(c => c[2]).join(' '); sc.appendChild(p);
  }); }
function closeMenu(to) { menu.classList.remove('open'); menu.setAttribute('aria-hidden', 'true'); menu.inert = true; (to || $('#mnb')).focus({ preventScroll: true }); }
menu.inert = true;
$('#mnb').addEventListener('click', e => { e.stopPropagation(); menu.inert = false; menu.classList.add('open'); menu.setAttribute('aria-hidden', 'false'); if (playing) setPlay(false); setTimeout(() => $('#mclose').focus({ preventScroll: true }), 60); });
$('#mclose').addEventListener('click', () => closeMenu());
menu.querySelectorAll('[data-t]').forEach(b => b.addEventListener('click', () => { closeMenu($('#pp')); seek(+b.dataset.t + .01); setPlay(true); }));
let idle = 0; function wake() { idle = performance.now(); document.body.classList.remove('idle'); }
addEventListener('pointermove', wake);
// Touch and mouse: drag looks around and pinch or scroll zooms, while playing or paused; a single tap
// only shows the controls; a double tap (or double click) plays or pauses. So looking never stops the film.
const PTR = new Map(); let drag = null, pinch = null, lookAt = -1e9, lastTap = null, tapTimer = 0;
function looked() { lookAt = performance.now(); }
canvas.addEventListener('pointerdown', e => {
  PTR.set(e.pointerId, { x: e.clientX, y: e.clientY }); try { canvas.setPointerCapture(e.pointerId); } catch (_) { }
  if (PTR.size === 2) { const [p, q] = [...PTR.values()]; pinch = { d: Math.hypot(p.x - q.x, p.y - q.y) || 1, zoom: ORB.zoom }; drag = null; }
  else if (PTR.size === 1) drag = { x: e.clientX, y: e.clientY, yaw: ORB.yaw, pitch: ORB.pitch, moved: false };
});
canvas.addEventListener('pointermove', e => {
  if (!PTR.has(e.pointerId)) return; PTR.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pinch && PTR.size >= 2) { const [p, q] = [...PTR.values()]; ORB.zoom = clamp(pinch.zoom * pinch.d / (Math.hypot(p.x - q.x, p.y - q.y) || 1), .35, 3); looked(); return; }
  if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (!drag.moved && Math.hypot(dx, dy) > 10) drag.moved = true;
  if (drag.moved) { ORB.yaw = drag.yaw - dx * .006; ORB.pitch = clamp(drag.pitch + dy * .005, -1.3, 1.3); looked(); }
});
function ptrEnd(e) {
  if (!PTR.has(e.pointerId)) return; PTR.delete(e.pointerId);
  if (pinch) { if (PTR.size < 2) pinch = null; drag = null; return; }
  const d = drag; drag = null; if (!started || !d || d.moved || e.type === 'pointercancel') return;
  if (info.classList.contains('open')) { closeInfo(false); return; }
  const now = performance.now();
  if (lastTap && now - lastTap.t < 320 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 40) { clearTimeout(tapTimer); lastTap = null; setPlay(!playing); return; }
  lastTap = { t: now, x: e.clientX, y: e.clientY }; wake();
}
canvas.addEventListener('pointerup', ptrEnd); canvas.addEventListener('pointercancel', ptrEnd);
canvas.addEventListener('dblclick', e => e.preventDefault());
canvas.addEventListener('wheel', e => { if (!started) return; e.preventDefault(); ORB.zoom = clamp(ORB.zoom * Math.exp(e.deltaY * .0012), .35, 3); looked(); }, { passive: false });
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const tg = e.target, onCtl = tg && tg.closest && tg.closest('button,a,input,select,textarea');
  if (!started) { if ((e.code === 'Space' || e.code === 'Enter') && !onCtl) { e.preventDefault(); begin(); } else revealShelf(); return; }
  if (menu.classList.contains('open')) { if (e.code === 'Escape') closeMenu(); return; }
  if (info.classList.contains('open')) { if (e.code === 'Escape') closeInfo(false); else if (e.code === 'Space' && !onCtl) { e.preventDefault(); closeInfo(false); } return; }
  if ((e.code === 'Space' || e.code === 'Enter') && onCtl) { wake(); return; } // the focused control handles its own key
  if (e.key === 'i' && HS.some(H => H.el.classList.contains('on'))) { openInfo(HS.find(H => H.el.classList.contains('on'))); return; }
  if (e.code === 'Space') { e.preventDefault(); setPlay(!playing); } else if (e.code === 'ArrowRight') go(1); else if (e.code === 'ArrowLeft') go(-1);
  else if (e.key === 'f') $('#fsb').click(); else if (e.key === 'm') $('#mute').click(); else if (e.key === 'c') $('#ccb').click(); wake();
});

/* ---------- hotspots: tap one to pause, fly the camera to it and read more ---------- */
// A small line chart under each slider: one series, so no legend; recessive grid; the marker follows the slider,
// and a tap or drag on the chart moves it. Text uses text colours, the line the accent.
function plot(X, box, sl, say) {
  const G = X.g, W = 300, Hh = 132, L = 44, R = 12, T = 14, B = 26, n = 64, xs = [], ys = [];
  for (let i = 0; i <= n; i++) { const x = X.min + (X.max - X.min) * i / n; xs.push(x); ys.push(G.f(x)); }
  const yMax = Math.max(...G.yt, ...ys), yMin = Math.min(0, ...G.yt);
  const px = x => L + (x - X.min) / (X.max - X.min) * (W - L - R), py = y => T + (1 - (y - yMin) / (yMax - yMin)) * (Hh - T - B);
  const fmt = G.yf || (v => (+v).toLocaleString()), xfmt = G.xf || (v => (+v).toLocaleString());
  const pts = xs.map((x, i) => `${px(x).toFixed(1)},${py(ys[i]).toFixed(1)}`).join(' ');
  let g = `<figure class="xg"><figcaption>${G.cap}</figcaption><svg viewBox="0 0 ${W} ${Hh}" role="img" aria-label="${G.cap}. Line chart; the slider value is marked."><defs><linearGradient id="xga" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--accent)" stop-opacity=".22"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></linearGradient></defs>`;
  G.yt.forEach(v => g += `<line class="gr" x1="${L}" x2="${W - R}" y1="${py(v)}" y2="${py(v)}"/><text class="yt" x="${L - 6}" y="${py(v) + 3.5}">${fmt(v)}</text>`);
  G.xt.forEach(v => g += `<text class="xt" x="${px(v)}" y="${Hh - 8}">${xfmt(v)}</text>`);
  g += `<text class="yl" x="${L}" y="9">${G.yl}</text><polygon class="ar" points="${px(X.min)},${py(yMin)} ${pts} ${px(X.max)},${py(yMin)}"/><polyline class="ln" points="${pts}"/><line class="cx" y1="${T}" y2="${Hh - B}"/><circle class="mk" r="5"/></svg></figure>`;
  box.insertAdjacentHTML('beforeend', g);
  const svg = box.querySelector('.xg svg'), mk = svg.querySelector('.mk'), cx = svg.querySelector('.cx');
  const mark = () => { const v = +sl.value, X0 = px(v), Y0 = py(G.f(v)); mk.setAttribute('cx', X0); mk.setAttribute('cy', Y0); cx.setAttribute('x1', X0); cx.setAttribute('x2', X0); };
  const pick = e => { const r = svg.getBoundingClientRect(), u = ((e.clientX - r.left) / r.width * W - L) / (W - L - R), st = X.step || 1;
    sl.value = Math.round(clamp(X.min + u * (X.max - X.min), X.min, X.max) / st) * st; say(); mark(); };
  sl.addEventListener('input', mark); mark();
  svg.addEventListener('pointerdown', e => { e.stopPropagation(); svg.setPointerCapture && svg.setPointerCapture(e.pointerId); pick(e); svg.onpointermove = pick; });
  svg.addEventListener('pointerup', e => { e.stopPropagation(); svg.onpointermove = null; });
}
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const XS = { // the small things to try inside an info card
  calendar: { label: 'Day of the cosmic year', min: 1, max: 365, v: 243, g: { cap: 'Time before today, by cosmic day', f: d => 13.8 * (1 - (d - 1) / 365), yl: 'billion yr', xt: [1, 91, 182, 274, 365], xf: d => ['Jan', 'Apr', 'Jul', 'Oct', 'Dec 31'][[1, 91, 182, 274, 365].indexOf(d)], yt: [0, 5, 10, 13.8] }, out: d => { const dt = new Date(Date.UTC(2025, 0, d)); const ago = 13.8 * (1 - (d - 1) / 365);
    return `<b>${MON[dt.getUTCMonth()]} ${dt.getUTCDate()}</b> on the cosmic calendar starts about <b>${ago >= 1 ? ago.toFixed(1) + ' billion' : Math.round(ago * 1000) + ' million'} years ago</b>. Each cosmic day is about 38 million real years.`; } },
  hubble: { label: 'Distance to a galaxy, in millions of light-years', min: 10, max: 1000, step: 10, v: 300, g: { cap: 'Speed away from us, by distance', f: d => 70 * d / 3.26, yl: 'km/s', xt: [10, 500, 1000], yt: [0, 10000, 20000], yf: v => v ? (v / 1000) + 'k' : '0' }, out: d => { const v = 70 * d / 3.26, r = v >= 1000 ? Math.round(v / 100) * 100 : Math.round(v / 10) * 10;
    return `A galaxy <b>${d.toLocaleString()} million light-years</b> away moves off at about <b>${r.toLocaleString()} km/s</b>. Twice as far, twice as fast. (Hubble's constant is about 70 km/s per megaparsec; measurements run from about 67 to 73.)`; } },
  neutron: { label: 'Protons for every neutron when fusion began', min: 2, max: 12, v: 7, g: { cap: 'Helium share of all matter, by mix', f: n => 200 / (1 + n), yl: '% helium', xt: [2, 7, 12], yt: [0, 25, 50, 67] }, out: n => { const y = 200 / (1 + n);
    return `With <b>${n} protons for every neutron</b>, almost every neutron ends up inside helium: about <b>${Math.round(y)}% helium</b> by mass, the rest hydrogen.${n === 7 ? ' This is the real ratio, and the 25% we measure.' : ''} Wait longer and more neutrons decay into protons, so less helium.`; } },
  cmb: { label: 'How much the universe has stretched since (redshift)', min: 0, max: 1100, step: 10, v: 1090, g: { cap: 'Afterglow temperature, by redshift', f: z => 2.725 * (1 + z), yl: 'kelvin', xt: [0, 550, 1100], yt: [0, 1500, 3000] }, out: z => { const T = 2.725 * (1 + z);
    return `At redshift <b>${z}</b> the afterglow was about <b>${T >= 100 ? Math.round(T).toLocaleString() : T.toFixed(1)} K</b>.${T > 2500 ? ' Hot enough to glow orange, like a lamp filament.' : T < 5 ? ' Today: a whisper of microwaves, 2.725 K.' : ''} The temperature falls in step with the stretch: T = 2.725 K × (1 + z).`; } }
};
const HOT = {
  open: [{ p: [0, 0, -900], on: x => x.T > 6, t: 'A spiral galaxy', b: 'Galaxies like this hold hundreds of billions of stars. Their hydrogen and most of their helium go back to the first minutes after the Big Bang, the part of the story this film tells.' }],
  cold: [{ p: [0, 0, 0], on: (x, k) => x.T > k.bang + 3, t: 'Everywhere at once', b: 'The Big Bang did not happen at one spot. Every point in space, including the one you are in now, took part in it. This picture shows the part we can see, shrinking back to something tiny and hot.' }],
  calendar: [{ p: ringAt(.67, 160), on: x => x.X >= .66, t: 'Play with the calendar', b: 'Squeeze 13.8 billion years into one year and the Sun forms at the end of August. Slide to any date and see how long ago it really was.', x: 'calendar' },
    { p: ringAt(.985, 160), on: x => x.X >= .69, t: 'When do we arrive?', b: 'Squeeze all 13.8 billion years into one calendar year.', q: { ask: 'On the cosmic calendar, when do modern humans show up?', opts: ['In mid-December', 'On December 31, in the afternoon', 'About 12 minutes before midnight on December 31'], ans: 2, why: 'Our species is about 300,000 years old. On a 13.8-billion-year calendar that is about 11 or 12 minutes. All of recorded history is the last 11 seconds or so.' } }],
  question: [{ p: [0, 0, -500], on: (x, k) => x.T > 6 && x.T < k.rewind, t: 'Farther means faster', b: 'Edwin Hubble, building on Vesto Slipher and Henrietta Leavitt, found in 1929 that distant galaxies recede faster than near ones. Try it with your own galaxy.', x: 'hubble' },
    { p: [260, -90, -700], on: (x, k) => x.T > k.hub, t: "Hubble's first age", b: 'Hubble got the idea right and the number wrong.', q: { ask: 'Hubble measured the expansion about seven times faster than we do today. Run the film backwards with his number. How old does the universe come out?', opts: ['About 2 billion years', 'About 14 billion years', 'About 100 billion years'], ans: 0, why: 'Faster expansion means a shorter trip back. His 500 km/s per megaparsec gives about 2 billion years, younger than rocks on Earth. Better distances later fixed it.' } }],
  evidence: [{ p: [-120, 0, 0], on: (x, k) => x.T > k.b2 + 1.5, t: 'Hydrogen', b: 'About three quarters of all normal matter by mass. The nuclei of almost every hydrogen atom you meet, including the ones in your body, formed in the first second. Whole atoms came 380,000 years later.' },
    { p: [0, 140, -200], on: (x, k) => x.T > k.s1, t: 'The pigeon problem', b: 'Two radio astronomers, one strange hiss.', q: { ask: 'In 1964 two radio astronomers heard a hiss from every direction. What did they blame first?', opts: ['A nearby radio station', 'Pigeon droppings in the antenna', 'The Sun'], ans: 1, why: 'Arno Penzias and Robert Wilson cleaned out the droppings. The hiss stayed. It was the afterglow of the Big Bang, and it won them the 1978 Nobel Prize in Physics.' } },
    { p: [175, 0, 0], on: (x, k) => x.T > k.b2 + 1.9, t: 'Helium', b: 'About one quarter by mass. Billions of years of stars have added only a little more. The Big Bang model predicts this mix, and it is what we find in the oldest, cleanest gas.' }],
  theories: [{ p: [-200, 0, 0], on: x => x.T > 2, t: 'Steady State', b: 'In 1948, the Steady State theory proposed that as space grew, new matter would quietly appear to fill the gaps, so the universe always looked the same and had no start.' },
    { p: [200, 0, 0], on: (x, k) => x.T > k.name, t: 'The Big Bang', b: 'It predicted a cold glow left over from a hot past. Arno Penzias and Robert Wilson found it by accident in 1964 and reported it in 1965, and Steady State never recovered.' },
    { p: [0, -130, 0], on: x => x.T > 1, t: 'Who named it?', b: 'The most famous name in science started on the radio.', q: { ask: 'Who gave the Big Bang its name?', opts: ['George Gamow, its biggest fan', 'Fred Hoyle, its biggest critic', 'Edwin Hubble'], ans: 1, why: 'Hoyle said it on BBC radio on 28 March 1949. He later said he meant a vivid picture, not an insult. He never accepted the theory.' } }],
  loaf: [{ p: [0, 0, 0], on: x => x.F > .3, t: 'Pick any raisin', b: 'Stand on any raisin and every other raisin moves away, the far ones fastest. No raisin is the center, and the loaf has no edge to see. Galaxies see each other the same way.' },
    { p: [70, 50, -40], on: x => x.F > .5, t: 'The fast raisin', b: 'Every raisin is the center of its own view.', q: { ask: 'Two raisins sit 1 cm and 3 cm from yours. The dough doubles in size. Which one moved farther?', opts: ['The 1 cm raisin', 'They moved the same', 'The 3 cm raisin, three times as far'], ans: 2, why: 'The near raisin ends 2 cm away, a move of 1 cm. The far one ends 6 cm away, a move of 3 cm, in the same time. Three times as far, three times as fast: that is Hubble\'s law.' } }],
  moments: [{ p: [0, 0, 0], on: x => x.T > 4, t: 'Quark soup', b: 'For the first millionth of a second, quarks and gluons flowed freely at more than a trillion degrees. Particle colliders recreate tiny drops of this soup today.' }],
  inflation: [{ p: [0, 0, -200], on: (x, k) => x.T > k.boom + 3, t: 'Why inflation?', b: 'In December 1979 Alan Guth wrote "spectacular realization" in his notebook. Inflation explains why the afterglow looks almost the same in every direction and where the first ripples came from. It is the leading theory, and it is not yet proven.' }],
  matter: [{ p: [0, 0, 0], on: (x, k) => x.T > k.ann + 7, t: 'One in a billion', b: 'For about every billion antiparticles there were a billion and one particles. Why the universe tipped that way is still an open question in physics.' },
    { p: [140, 70, 0], on: (x, k) => x.T > k.ann + 7, t: 'Survivors', b: 'Matter and antimatter cancel each other into light.', q: { ask: 'Out of every two billion and one particles made, how many were left after the great annihilation?', opts: ['One', 'About a million', 'About a billion'], ans: 0, why: 'A billion matter particles met a billion antimatter particles and became light. One was left over. Every star and every person is made of those leftovers.' } }],
  forge: [{ p: [0, 0, 0], on: (x, k) => x.T > k.mix + 1, t: 'Twenty minutes of fusion', b: 'By about twenty minutes the universe was too cool and thin to fuse more. Carbon, oxygen, iron and the rest had to wait for stars, in episode two. Slide to change the starting mix and see how much helium comes out.', x: 'neutron' }],
  fog: [{ p: [0, 0, -500], on: (x, k) => x.T > k.lift + 2, t: 'Light, cooled by stretching', b: 'When the fog cleared, the light was about 3,000 K. Space has stretched about 1,100 times since, and the light cooled with it. Slide to watch it cool.', x: 'cmb' }]
};
const HBOX = $('#hot'); let HS = [], HSCENE = -1;
const FOCUS = { p: null, k: 0, on: false };
function buildHot(si) {
  HBOX.textContent = ''; HS = []; HSCENE = si; const s = SC[si]; if (!s) return;
  for (const H of HOT[s.id] || []) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'hs'; b.setAttribute('aria-label', (H.q ? 'Challenge: ' : 'More about: ') + H.t);
    b.innerHTML = `<i>${H.q ? '?' : ''}</i><span>${H.q ? 'Challenge: ' : ''}${H.t}</span>`; if (H.q) b.classList.add('q');
    const side = HS.length % 2, E = { ...H, el: b, k: s.k, at: null, side, slot: HS.filter(o => o.side === side).length }; b.addEventListener('click', e => { e.stopPropagation(); openInfo(E); });
    HBOX.appendChild(b); HS.push(E);
  }
}
const HOLD = 10; // seconds a side card stays while the film plays, then it fades; paused, every live one shows
let CLOCKBOT = 0;
function placeHot(x) {
  const w = innerWidth, h = innerHeight;
  HUDR = hudRects(); const c = HUDR.find(R => R.hud && R.top < h * .5 && R.x < w * .5); CLOCKBOT = c ? c.bot : 0; // the chapter title's bottom edge; on a phone a band under it is kept for name captions, so cards start below that
  for (const H of HS) {
    const on = H.on(x, H.k);
    if (!on || (H.at != null && t < H.at - .5)) H.at = null; else if (H.at == null) H.at = t; // when it first showed
    const vis = on && (!playing || t - H.at < HOLD), right = !!H.side; H.vis = vis;
    if (vis) { const top = Math.max(w < 700 ? h * .3 : h * .36, CLOCKBOT + (w < 700 ? 72 : 12) + (H.h || 44) / 2), y = top + (w < 700 ? (H.slot * 2 + H.side) * 54 : H.slot * 58); H.el.classList.toggle('lft', right); // a fixed row per card, so none moves when another fades; a narrow screen gives each card a row of its own, left and right in turn
      if (!H.w || H.ww !== w) { H.w = H.el.offsetWidth || 160; H.h = H.el.offsetHeight || 44; H.ww = w; }
      H.cx = right ? w - 12 - H.w / 2 : 12 + H.w / 2; H.cy = y;
      H.el.style.transform = right ? `translate(${(w - 12).toFixed(1)}px,${y.toFixed(1)}px) translate(-100%,-50%)` : `translate(12px,${y.toFixed(1)}px) translate(0,-50%)`; }
    if (H.el.classList.contains('on') !== vis) { H.el.classList.toggle('on', vis); H.el.tabIndex = vis ? 0 : -1; }
  }
}
const info = $('#info'); let infoFrom = null;
const SOLVED = new Map(); // challenge title -> the choice picked (this visit only; nothing is stored)
function score() { const all = Object.values(HOT).flat().filter(H => H.q), right = all.filter(H => SOLVED.get(H.t) === H.q.ans).length, el = $('#score');
  if (el) el.textContent = SOLVED.size ? `Challenges: ${right} right out of ${SOLVED.size} tried, of ${all.length} in the film.` : `${all.length} challenges are hidden in the film. Look for the cards marked with a question mark at the sides.`; }
function openInfo(H) {
  if (playing) setPlay(false); if (H.at != null && t - H.at > 1.5) { seek(H.at + .5); H.at = t; }
  FOCUS.p = H.p; FOCUS.on = true; infoFrom = document.activeElement;
  $('#ih').textContent = H.t; $('#ib').textContent = H.b; const xs = $('#ix'); xs.textContent = '';
  $('#info .k').textContent = H.q ? 'Challenge' : 'Explore';
  if (H.q) { const q = H.q, done = SOLVED.get(H.t); xs.innerHTML = `<p class="qa">${q.ask}</p><div class="qo" role="group" aria-label="Choices"></div><p id="qw" tabindex="-1" aria-live="polite"></p>`;
    const box = xs.querySelector('.qo'), why = xs.querySelector('#qw');
    const reveal = (pick) => { box.querySelectorAll('button').forEach((b, j) => { b.disabled = true; b.classList.toggle('right', j === q.ans); b.classList.toggle('wrong', j === pick && pick !== q.ans); b.setAttribute('aria-label', q.opts[j] + (j === q.ans ? ' (correct answer)' : j === pick ? ' (your answer)' : '')); });
      why.innerHTML = pick === q.ans ? `<b class="ok">Right.</b> ${q.why}` : `<b class="no">Not quite.</b> The answer: ${q.opts[q.ans]}. ${q.why}`; };
    q.opts.forEach((o, j) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = o; b.addEventListener('click', e => { e.stopPropagation(); if (!SOLVED.has(H.t)) { SOLVED.set(H.t, j); score(); } reveal(SOLVED.get(H.t)); why.focus({ preventScroll: true }); }); box.appendChild(b); });
    if (done !== undefined) reveal(done); }
  const X = H.x && XS[H.x];
  if (X) { xs.innerHTML = `<label for="isl">${X.label}</label><input id="isl" type="range" min="${X.min}" max="${X.max}" step="${X.step || 1}" value="${X.v}"><p id="iout"></p>`;
    const sl = $('#isl'), out = $('#iout'), say = () => { out.innerHTML = X.out(+sl.value); sl.setAttribute('aria-valuetext', out.textContent); }; sl.addEventListener('input', say); sl.addEventListener('keydown', e => { if (e.key !== 'Escape') e.stopPropagation(); }); say(); if (X.g) plot(X, xs, sl, say); }
  info.classList.add('open'); info.setAttribute('aria-hidden', 'false'); $('#iplay').focus({ preventScroll: true });
}
function closeInfo(resume) {
  if (!info.classList.contains('open')) return; info.classList.remove('open'); info.setAttribute('aria-hidden', 'true'); FOCUS.on = false;
  if (resume) setPlay(true); else if (infoFrom && infoFrom.focus && document.contains(infoFrom)) infoFrom.focus({ preventScroll: true });
}
$('#iplay').addEventListener('click', e => { e.stopPropagation(); closeInfo(true); });
$('#iclose').addEventListener('click', e => { e.stopPropagation(); closeInfo(false); });

/* ---------- the series shelf: this episode, the episodes still to come (locked), and side stories ---------- */
// When an episode or story is made, give it an href and its card becomes a link. Until then it shows Coming soon.
const SERIES = [ // from the first instant to the Copper Age, about 7,000 years ago
  { n: 1, t: 'The Birth of Everything', d: 'The Big Bang, how we know, the first three minutes', href: '#play', now: true },
  { n: 2, t: 'Stardust and the Young Earth', d: 'The first stars, the Sun and Earth, the Moon, and the first microbes', href: '' },
  { n: 3, t: 'The Breath of Life', d: 'Microbes make oxygen, Snowball Earth, the first animals in the sea', href: '' },
  { n: 4, t: 'Out of the Water', d: 'The Cambrian explosion, fish, and the first plants and animals on land', href: '' },
  { n: 5, t: 'The Age of Reptiles', d: 'The Great Dying, the dinosaurs, and the asteroid', href: '' },
  { n: 6, t: 'Rise of the Mammals', d: 'Mammals take over, primates, and the first apes that walk upright', href: '' },
  { n: 7, t: 'The Human Story', d: 'Fire, tools, Homo sapiens, and the walk out of Africa', href: '' },
  { n: 8, t: 'The First Farmers', d: 'The Ice Age ends, farming begins, and the first towns rise', href: '' },
  { n: 9, t: 'The Copper Age', d: 'The first metal is smelted and the first cities are near', href: '' }
];
const STORIES = [
  { t: 'The Pigeon Problem', d: '1964: two radio astronomers blamed pigeons for a hiss. It was the afterglow of creation.', g: 'teal', href: '' },
  { t: 'The Priest and the Primeval Atom', d: 'Georges Lemaître, a Catholic priest, said in 1927 that the universe is expanding.', g: 'amber', href: '' },
  { t: 'The Woman Who Measured the Sky', d: 'Henrietta Leavitt found the star rule that let Hubble measure distance.', g: 'flare', href: '' },
  { t: 'The Nickname That Stuck', d: 'Fred Hoyle called it a "Big Bang" on BBC radio in 1949. He said he meant no insult. The name stuck.', g: 'mag', href: '' },
  { t: "Einstein's Biggest Blunder", d: 'He added a term to keep the universe still, and later called it a mistake. It may be back as dark energy.', g: 'teal', href: '' },
  { t: 'Cosmic Eggs', d: 'Creation myths from India, China and Greece that begin with an egg.', g: 'amber', href: '' },
  { t: 'What Came Before?', d: 'Cyclic universes, a multiverse, or no before at all.', g: 'mag', href: '' }
];
const LOCK = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';
function card(o, kind) {
  const live = !!o.href, el = document.createElement(live ? (o.now ? 'button' : 'a') : 'div');
  el.className = `sc ${kind}${live ? '' : ' locked'}${o.now ? ' now' : ''}`;
  if (live && !o.now) el.href = o.href; if (o.now) el.type = 'button';
  el.setAttribute('role', 'listitem'); if (!live) { el.setAttribute('aria-label', `${kind === 'ep' ? 'Episode ' + o.n + ': ' : ''}${o.t}. Coming soon.`); }
  const top = kind === 'ep' ? `<span class="en">${String(o.n).padStart(2, '0')}</span>` : `<span class="sg g-${o.g}"></span>`;
  el.innerHTML = `<span class="art">${top}${live ? (o.now ? '<span class="tag">Watch now</span>' : '') : `<span class="tag soon">${LOCK}Coming soon</span>`}</span><span class="sk">${kind === 'ep' ? 'Episode ' + o.n : 'Side story'}</span><span class="st">${o.t}</span><span class="sd">${o.d}</span>`;
  if (o.now) el.addEventListener('click', e => { e.stopPropagation(); if (!started) begin(); else { closeMenu($('#pp')); seek(0); setPlay(true); } });
  return el;
}
function shelf(root) {
  root.textContent = '';
  for (const [title, list, kind] of [['Origins · the series', SERIES, 'ep'], ['Side stories', STORIES, 'story']]) {
    const h = document.createElement('h3'); h.className = 'rh'; h.innerHTML = title + (kind === 'story' ? ' <small>Coming soon</small>' : ''); root.appendChild(h);
    const row = document.createElement('div'); row.className = 'row'; row.setAttribute('role', 'list'); list.forEach(o => row.appendChild(card(o, kind))); root.appendChild(row);
  }
}
shelf($('#shelf')); shelf($('#mshelf')); score();
{ const nx = SERIES[1], b = $('#nextb'); if (nx.href) { b.textContent = 'Watch episode two'; b.disabled = false; b.addEventListener('click', () => location.href = nx.href); } }

/* ---------- loader: fetch the narration, then Begin ---------- */
const beginBtn = $('#begin'); hudEl.inert = true;
async function preload() {
  let ok = 0; const bar = $('#lbar'), step = $('#lstep');
  if (!GLOK) { step.textContent = 'This film needs WebGL, which this browser has turned off.'; $('#loader').classList.add('nogl'); }
  await Promise.all(SC.map(async (s, i) => {
    try { const r = await fetch(s.file); if (!r.ok) throw 0; BLOBS[i] = URL.createObjectURL(await r.blob()); ok++; } catch (e) { }
    bar.style.width = (100 * (Object.keys(BLOBS).length) / SC.length) + '%';
  }));
  if (GLOK) step.textContent = ok === SC.length ? 'Narration ready' : `Narration: ${ok} of ${SC.length} parts loaded`;
  beginBtn.disabled = !GLOK;
}
function begin() {
  if (started || beginBtn.disabled) return; started = true; COVER = false; t = 0; clearTimeout(shelfT);
  vo.src = BLOBS[0] || SC[0].file; vo.play().then(() => vo.pause()).catch(() => { }); // unlock the media element on this tap
  $('#loader').classList.add('gone'); hudEl.inert = false; hudEl.classList.add('on');
  const m = /[#&](t|ch)=(\d+(?:\.\d+)?)/.exec(location.hash || ''); if (m) seek(m[1] === 't' ? +m[2] : (SC.find(x => x.n === +m[2]) || SC[0]).t0 + .01);
  setPlay(true);
}
beginBtn.addEventListener('click', begin);

function loop(now) {
  const dt = Math.min(.1, (now - last) / 1000); last = now; WALL += dt;
  if (started && playing && !drag && !pinch && now - lookAt > 4000) { const e = 1 - Math.exp(-dt * .9); ORB.yaw -= ORB.yaw * e; ORB.pitch -= ORB.pitch * e; ORB.zoom += (1 - ORB.zoom) * e; }
  FOCUS.k = REDUCED ? (FOCUS.on ? 1 : 0) : clamp(FOCUS.k + (FOCUS.on ? dt / 1.6 : -dt / 1.2));
  if (GLOK) { FT.push(dt); if (FT.length > 90) { FT.sort((a, b) => a - b); const med = FT[45]; FT.length = 0;
      if (med > 1 / 40 && DRAW > N * .3) { DRAW = Math.floor(DRAW * .75); GEO.setDrawRange(0, DRAW); } } }
  if (started && playing) { t += dt; if (t >= TOTAL) { t = TOTAL - .01; setPlay(false); $('#end').classList.add('on'); } }
  if (started) { voFrame(t, playing); audioFrame(t, playing); caption(t); hud(t); if (playing && now - idle > 3800) document.body.classList.add('idle'); }
  frame(t, WALL);
  requestAnimationFrame(loop);
}
{ const inp = $('#age'), out = $('#you');
  const sayYou = () => { const a = +inp.value; if (!(a > 0 && a < 130)) { out.textContent = ''; return; }
    const secs = a * 365.25 * 86400 / (13.8e9 * 365.25 * 86400 / (365.25 * 86400)); // a year of film = 13.8 billion years
    out.innerHTML = `On the cosmic calendar your ${a} years take <b>${secs < .1 ? secs.toFixed(3) : secs.toFixed(2)} seconds</b>, the last blink before midnight on December 31.${byId('moments') ? ` The hydrogen in your body is older: its nuclei formed in chapter ${byId('moments').n}, in the first second.` : ''}`; };
  inp.addEventListener('input', sayYou); inp.addEventListener('keydown', e => e.stopPropagation()); }
$('#again').addEventListener('click', e => { e.stopPropagation(); $('#end').classList.remove('on'); seek(0); setPlay(true); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) return; if (playing) setPlay(false); if (SND.ac && SND.ac.state === 'running') SND.ac.suspend(); });
let shelfT = 0; function revealShelf() { if (started) return; clearTimeout(shelfT); $('#loader').classList.add('shelfon'); }
$('#loader').addEventListener('wheel', revealShelf, { passive: true }); $('#loader').addEventListener('touchmove', revealShelf, { passive: true });
$('#more').addEventListener('click', e => { e.stopPropagation(); revealShelf(); setTimeout(() => $('#shelf').scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'nearest' }), 80); const c = $('#shelf .sc'); if (c) { c.tabIndex = c.tabIndex < 0 ? 0 : c.tabIndex; c.focus({ preventScroll: true }); } });
if (GLOK) resize();
preload().then(() => { shelfT = setTimeout(revealShelf, REDUCED ? 1500 : 4200); });
requestAnimationFrame(loop);
window.HOTCHECK = () => { const r = {}; let ok = 0; for (const k in HOT) for (const H of HOT[k]) { const sc = byId(k); if (!sc) { r[k] = 'no scene'; continue; } try { H.on({ X: 0, T: 999, F: 1 }, sc.k); openInfo(H); if (H.x) { const o = XS[H.x]; [o.min, o.v, o.max].forEach(v => { const h = o.out(v); if (!h || /NaN|undefined/.test(h)) r[k + ':' + v] = h; }); } closeInfo(false); ok++; } catch (e) { r[k] = String(e); } } r.ok = ok; return r; };
window.__doc = { total: TOTAL, scenes: SC.length, frame: (x, cover) => { COVER = !!cover; t = x; frame(x, x); return true; } };
