const fs=require('fs');
// Builds the full-screen film page (site/index.html) from film.html and engine.js.
let s=fs.readFileSync('film.html','utf8');
s=s.replace('/*ENGINE*/',()=>fs.readFileSync('engine.js','utf8'))
 .replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>fs.readFileSync('vo.json','utf8')).replace('/*SCENES*/',()=>fs.readFileSync('scenes.js','utf8'));
fs.mkdirSync('site',{recursive:true});fs.writeFileSync('site/index.html',s);console.log('bytes',s.length);
