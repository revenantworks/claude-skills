const HELP=`Build the export page: src.html + scenes.js + geo.json + vo.json -> index.html.
Run it in the episode folder. Without vo.json every scene gets a draft length.
Example: node build.js`;
if(process.argv.slice(2).some(a=>a==='-h'||a==='--help')){console.log(HELP);process.exit(0);}
const need=(f,how)=>{if(!require('fs').existsSync(f)){console.error(`build: ${f} is missing here. ${how}`);process.exit(1);}};
need('src.html','Copy assets/ into the episode folder.');need('scenes.js','Write the scenes first.');need('geo.json','Run node prep.js.');
for(const f of ['@fontsource-variable/oswald','@fontsource/ibm-plex-mono'])need('node_modules/'+f,'Run npm i.');
// The shipped files hold the first film (America in Maps). Say so when its words are still in another film.
const EXAMPLE=/America in Maps|(discovery|exploration) of North America|Who reached this continent first/;
const isExample=s=>/id"?\s*:\s*['"]desoto['"]/.test(s)&&/id"?\s*:\s*['"]roanoke['"]/.test(s);
const fs=require('fs');
const b64=(f)=>fs.readFileSync(f).toString('base64');
const ff=(fam,w,st,file)=>`@font-face{font-family:${fam};font-weight:${w};font-style:${st};font-display:swap;src:url(data:font/woff2;base64,${b64(file)}) format('woff2')}`;
const fonts=[`@font-face{font-family:'Oswald';font-weight:100 900;font-style:normal;font-display:swap;src:url(data:font/woff2;base64,${b64('node_modules/@fontsource-variable/oswald/files/oswald-latin-wght-normal.woff2')}) format('woff2')}`,
 ...[400,600].map(w=>ff("'IBM Plex Mono'",w,'normal','node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-'+w+'-normal.woff2'))].join('\n');
let s=fs.readFileSync('src.html','utf8');
// Before the voice exists (or after a scene was added) every scene gets 12 s, so render.py info has a page to read.
const scenes=fs.readFileSync('scenes.js','utf8'), ids=[...scenes.matchAll(/\{\s*"?id"?\s*:\s*['"]([^'"]+)['"]/g)];
let vo=fs.existsSync('vo.json')?fs.readFileSync('vo.json','utf8'):'[]';const timed=JSON.parse(vo).length;
if(timed!==ids.length){vo=JSON.stringify(ids.map(()=>({dur:12,sent:[]})));console.log('draft timing: vo.json times',timed,'of',ids.length,'scenes; run tts.py and mkvo.py, then build again');}
s=s.replace('/*FONTS*/',()=>fonts).replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>vo).replace('/*SCENES*/',()=>scenes);
fs.writeFileSync('index.html',s);console.log('bytes',s.length);
if(!isExample(scenes))for(const f of ['scenes.js','src.html','film.html'])if(fs.existsSync(f)){const m=EXAMPLE.exec(fs.readFileSync(f,'utf8'));if(m)console.warn(`WARNING: ${f} still holds the example film's text: "${m[0]}". Change it before you publish.`);}
