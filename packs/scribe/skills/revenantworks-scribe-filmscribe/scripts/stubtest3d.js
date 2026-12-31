const HELP=`Play a built 3D film page in a stubbed browser and count its errors; exits 1 when there are any.
It runs the logic, not the picture. Example: node stubtest3d.js film3d.html`;
if(process.argv.slice(2).some(a=>a==='-h'||a==='--help')){console.log(HELP);process.exit(0);}
const need=(f,how)=>{if(!require('fs').existsSync(f)){console.error(`stubtest3d: ${f} is missing here. ${how}`);process.exit(1);}};
const PAGE=process.argv[2];if(!PAGE){console.error('stubtest3d: name the page, for example: node stubtest3d.js film3d.html');process.exit(1);}
need(PAGE,'Run python build3d.py.');
// Stub test for the 3D film page: node stubtest3d.js film3d.html. Mocks THREE, the DOM and Web Audio, renders every 0.25 s of the timeline, then plays the whole film through the real loop.
const fs=require('fs');const html=fs.readFileSync(PAGE,'utf8');
const found=/<script>\r?\n([\s\S]*?)<\/script>/.exec(html);if(!found){console.error(`stubtest3d: ${PAGE} holds no film script`);process.exit(1);}
const js=found[1];
const errs=[];
function El(tag){const o={tagName:tag,children:[],style:{},dataset:{},classList:{s:new Set(),add(...a){a.forEach(x=>this.s.add(x))},remove(...a){a.forEach(x=>this.s.delete(x))},toggle(x,f){if(f===undefined)f=!this.s.has(x);f?this.s.add(x):this.s.delete(x);return f},contains(x){return this.s.has(x)}},
 _l:{},addEventListener(e,f){(this._l[e]=this._l[e]||[]).push(f)},appendChild(c){this.children.push(c);return c},setAttribute(){},getBoundingClientRect(){return{left:0,width:1000}},querySelectorAll(){return []},querySelector(){return El('q')},insertAdjacentHTML(){},setPointerCapture(){},offsetWidth:10,closest(){return null},focus(){},scrollIntoView(){},contains(){return true},
 set textContent(v){this._t=v;if(v==='')this.children=[]},get textContent(){return this._t||''},innerHTML:'',disabled:false,value:''};return o}
const els={};const $=s=>els[s]||(els[s]=El(s));
global.window=global;global.document={querySelector:$,createElement:El,body:El('body'),documentElement:El('html'),fullscreenElement:null,activeElement:null,hidden:false,contains:()=>true,addEventListener(){}};
global.matchMedia=()=>({matches:false});global.innerWidth=1280;global.innerHeight=720;global.devicePixelRatio=1;global.location={hash:'#ch=3'};
let rafs=[];global.requestAnimationFrame=f=>rafs.push(f);global.performance={now:()=>0};global.addEventListener=()=>{};
global.URL={createObjectURL:()=>'blob:x'};global.fetch=async()=>({ok:true,blob:async()=>({})});
class Aud{constructor(){this.paused=true;this.readyState=4;this.currentTime=0;this.src=''}play(){this.paused=false;return Promise.resolve()}pause(){this.paused=true}}global.Audio=Aud;
function Node(){return new Proxy(function(){},{get:(t,k)=>k==='connect'||k==='start'||k==='stop'?()=>{}:(k in t?t[k]:(t[k]=Node())),apply:()=>Node(),construct:()=>Node(),set:(t,k,v)=>{t[k]=v;return true}})}
global.AudioContext=function(){const n=Node();n.sampleRate=44100;n.currentTime=0;n.createBuffer=()=>({getChannelData:()=>new Float32Array(10)});return n};
// THREE mock
const V=()=>({x:0,y:0,z:0,set(a,b,c){this.x=a;this.y=b;this.z=c;return this},copy(o){return this},project(){this.z=.5;return this},setRGB(){},value:0});
class O{constructor(){this.uniforms={};this.position=V()}add(){}lookAt(){}updateMatrixWorld(){}updateProjectionMatrix(){}setAttribute(){}setDrawRange(a,b){O.dr=b}setSize(){}}
global.THREE={Scene:O,PerspectiveCamera:O,OrthographicCamera:O,BufferGeometry:O,BufferAttribute:O,Points:O,Mesh:O,PlaneGeometry:O,WebGLRenderTarget:class extends O{constructor(){super();this.texture={}}},
 ShaderMaterial:class{constructor(o){this.uniforms=o.uniforms;if(!/void main/.test(o.fragmentShader))errs.push('frag')}},Color:function(){return V()},Vector2:function(){return V()},Vector3:function(){return V()},
 AdditiveBlending:1,LinearFilter:1,RGBAFormat:1,HalfFloatType:1,UnsignedByteType:1,
 WebGLRenderer:class{constructor(){this.capabilities={isWebGL2:true}}getContext(){return{getExtension:()=>1}}setRenderTarget(){}clear(){}render(){}setPixelRatio(){}setSize(){}}};
eval(js);
(async()=>{await new Promise(r=>setTimeout(r,20));
 const D=window.__doc;console.log('total',D.total,'scenes',D.scenes);
 for(let x=0;x<D.total;x+=0.25)D.frame(x,false);D.frame(0,true);
 // run the real loop: begin, play through
 const b=els['#begin'];b._l.click[0]();let now=0;
 for(let i=0;i<60*460;i++){now+=1000/60;performance.now=()=>now;const f=rafs.shift();if(f)f(now);}
 console.log('end shown',els['#end'].classList.contains('on'),'tm',els['#tm'].textContent,'ticks',els['#ticks'].children.length,'chap',els['#chap'].children.length);
 els['#age'].value='40';els['#age']._l.input[0]();console.log(els['#you'].innerHTML);
 // hotspots: open every one (and its slider ends); the series shelf builds in both places
 const hc=window.HOTCHECK?window.HOTCHECK():{ok:0};console.log('hot',JSON.stringify(hc));if(Object.keys(hc).length>1)errs.push('hotspot check: '+JSON.stringify(hc));
 if(els['#shelf'])console.log('shelf',els['#shelf'].children.length,'mshelf',els['#mshelf'].children.length);
 console.log('errors',errs.length);if(errs.length){console.log(errs.join('\n'));process.exitCode=1;}
})().catch(e=>{console.log('FAIL',e.stack);process.exitCode=1;});
