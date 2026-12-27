const fs=require('fs');
const b64=(f)=>fs.readFileSync(f).toString('base64');
const ff=(fam,w,st,file)=>`@font-face{font-family:${fam};font-weight:${w};font-style:${st};font-display:swap;src:url(data:font/woff2;base64,${b64(file)}) format('woff2')}`;
const I='node_modules/@fontsource/inter/files/inter-latin-', C='node_modules/@fontsource/cinzel/files/cinzel-latin-';
const fonts=[`@font-face{font-family:'Oswald';font-weight:100 900;font-style:normal;font-display:swap;src:url(data:font/woff2;base64,${b64('node_modules/@fontsource-variable/oswald/files/oswald-latin-wght-normal.woff2')}) format('woff2')}`,
 ...[400,600].map(w=>ff("'IBM Plex Mono'",w,'normal','node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-'+w+'-normal.woff2'))].join('\n');
let s=fs.readFileSync('src.html','utf8');
// Before the voice exists (or after a scene was added) every scene gets 12 s, so render.py info has a page to read.
const scenes=fs.readFileSync('scenes.js','utf8'), ids=[...scenes.matchAll(/\{\s*"?id"?\s*:\s*['"]([^'"]+)['"]/g)];
let vo=fs.existsSync('vo.json')?fs.readFileSync('vo.json','utf8'):'[]';const timed=JSON.parse(vo).length;
if(timed!==ids.length){vo=JSON.stringify(ids.map(()=>({dur:12,sent:[]})));console.log('draft timing: vo.json times',timed,'of',ids.length,'scenes; run tts.py and mkvo.py, then build again');}
s=s.replace('/*FONTS*/',()=>fonts).replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>vo).replace('/*SCENES*/',()=>scenes);
fs.writeFileSync('index.html',s);console.log('bytes',s.length);
