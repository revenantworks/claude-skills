const fs=require('fs');
// Builds the export page (index.html) from src.html. Fonts are system stacks; to embed your own,
// add @font-face rules to src.html's <style> and change DISP and MONO in the engine.
let s=fs.readFileSync('src.html','utf8');
s=s.replace('/*GEO*/',()=>fs.readFileSync('geo.json','utf8')).replace('/*VOICE*/',()=>fs.readFileSync('vo.json','utf8')).replace('/*SCENES*/',()=>fs.readFileSync('scenes.js','utf8'));
fs.writeFileSync('index.html',s);console.log('bytes',s.length);
