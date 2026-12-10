const fs=require('fs');
const src=fs.readFileSync('src.html','utf8');
const fonts=src.slice(src.indexOf('/*FONTS*/'),src.indexOf('/*FONTS*/')+9);
let b=fs.readFileSync('build.js','utf8');
// reuse the font block from build.js
const b64=(f)=>fs.readFileSync(f).toString('base64');
const ff=(fam,w,st,file)=>`@font-face{font-family:${fam};font-weight:${w};font-style:${st};font-display:swap;src:url(data:font/woff2;base64,${b64(file)}) format('woff2')}`;
const F=[`@font-face{font-family:'Oswald';font-weight:100 900;font-style:normal;font-display:swap;src:url(data:font/woff2;base64,${b64('node_modules/@fontsource-variable/oswald/files/oswald-latin-wght-normal.woff2')}) format('woff2')}`,
 ...[400,600].map(w=>ff("'IBM Plex Mono'",w,'normal','node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-'+w+'-normal.woff2'))].join('\n');
let s=fs.readFileSync('film.html','utf8');
s=s.replace('/*FONTS*/',()=>F).replace('/*ENGINE*/',()=>fs.readFileSync('engine.js','utf8'))
 .replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>fs.readFileSync('vo.json','utf8')).replace('/*SCENES*/',()=>fs.readFileSync('scenes.js','utf8'));
fs.mkdirSync('site',{recursive:true});fs.writeFileSync('site/index.html',s);console.log('bytes',s.length);
