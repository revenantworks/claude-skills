const fs=require('fs');
const b64=(f)=>fs.readFileSync(f).toString('base64');
const ff=(fam,w,st,file)=>`@font-face{font-family:${fam};font-weight:${w};font-style:${st};font-display:swap;src:url(data:font/woff2;base64,${b64(file)}) format('woff2')}`;
const I='node_modules/@fontsource/inter/files/inter-latin-', C='node_modules/@fontsource/cinzel/files/cinzel-latin-';
const fonts=[`@font-face{font-family:'Oswald';font-weight:100 900;font-style:normal;font-display:swap;src:url(data:font/woff2;base64,${b64('node_modules/@fontsource-variable/oswald/files/oswald-latin-wght-normal.woff2')}) format('woff2')}`,
 ...[400,600].map(w=>ff("'IBM Plex Mono'",w,'normal','node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-'+w+'-normal.woff2'))].join('\n');
let s=fs.readFileSync('src.html','utf8');
s=s.replace('/*FONTS*/',()=>fonts).replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>fs.readFileSync('vo.json','utf8')).replace('/*SCENES*/',()=>fs.readFileSync('scenes.js','utf8'));
fs.writeFileSync('index.html',s);console.log('bytes',s.length);
