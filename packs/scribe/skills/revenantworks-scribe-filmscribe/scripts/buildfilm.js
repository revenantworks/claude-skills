const HELP=`Build the full-screen film page: film.html + engine.js + scenes.js + geo.json + vo.json -> site/index.html.
Run it in the episode folder after python make_engine.py.
Example: node buildfilm.js`;
if(process.argv.slice(2).some(a=>a==='-h'||a==='--help')){console.log(HELP);process.exit(0);}
const need=(f,how)=>{if(!require('fs').existsSync(f)){console.error(`buildfilm: ${f} is missing here. ${how}`);process.exit(1);}};
need('film.html','Copy assets/ into the episode folder.');need('engine.js','Run python make_engine.py.');need('scenes.js','Write the scenes first.');need('geo.json','Run node prep.js.');need('vo.json','Run python tts.py and python mkvo.py.');
for(const f of ['@fontsource-variable/oswald','@fontsource/ibm-plex-mono'])need('node_modules/'+f,'Run npm i.');
const fs=require('fs');
const b64=(f)=>fs.readFileSync(f).toString('base64');
const ff=(fam,w,st,file)=>`@font-face{font-family:${fam};font-weight:${w};font-style:${st};font-display:swap;src:url(data:font/woff2;base64,${b64(file)}) format('woff2')}`;
const F=[`@font-face{font-family:'Oswald';font-weight:100 900;font-style:normal;font-display:swap;src:url(data:font/woff2;base64,${b64('node_modules/@fontsource-variable/oswald/files/oswald-latin-wght-normal.woff2')}) format('woff2')}`,
 ...[400,600].map(w=>ff("'IBM Plex Mono'",w,'normal','node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-'+w+'-normal.woff2'))].join('\n');
let s=fs.readFileSync('film.html','utf8');
s=s.replace('/*FONTS*/',()=>F).replace('/*ENGINE*/',()=>fs.readFileSync('engine.js','utf8'))
 .replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>fs.readFileSync('vo.json','utf8')).replace('/*SCENES*/',()=>fs.readFileSync('scenes.js','utf8'));
fs.mkdirSync('site',{recursive:true});fs.writeFileSync('site/index.html',s);console.log('bytes',s.length);
