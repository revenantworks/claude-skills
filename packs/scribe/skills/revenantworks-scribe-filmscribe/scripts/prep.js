const HELP=`Build geo.json (land, lakes, rivers, state lines, detailed coast boxes) from the npm map packages.
Run it in the episode folder after npm i. Set inRegion and BOXES to your film's area first.
Example: node prep.js`;
if(process.argv.slice(2).some(a=>a==='-h'||a==='--help')){console.log(HELP);process.exit(0);}
const need=(f,how)=>{if(!require('fs').existsSync(f)){console.error(`prep: ${f} is missing here. ${how}`);process.exit(1);}};
for(const f of ['topojson-client','d3','world-atlas','us-atlas','@geo-maps/earth-lakes-10km','@geo-maps/earth-rivers-10km'])need('node_modules/'+f,'Run npm i.');
// Build a compact geo bundle for the documentary map.
const fs = require('fs');
const topo = require('topojson-client');
const d3 = require('d3');
const W = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));

const inRegion = ([x, y]) => y > -2 && y < 84 && (x < 22 || x > 140);
const r = (v) => Math.round(v * 100) / 100;

// Drop points closer than tol degrees to the last kept point.
function thin(ring, tol, open) {
  const out = [];
  let last = null;
  for (const p of ring) {
    const q = [r(p[0]), r(p[1])];
    if (!last || Math.abs(q[0] - last[0]) + Math.abs(q[1] - last[1]) >= tol) { out.push(q); last = q; }
  }
  if (!open && out.length && (out[0][0] !== out[out.length - 1][0] || out[0][1] !== out[out.length - 1][1])) out.push(out[0]);
  return out;
}
function polys(geom) {
  if (!geom) return [];
  if (geom.type === 'Polygon') return [geom.coordinates];
  if (geom.type === 'MultiPolygon') return geom.coordinates;
  return [];
}
function packPolys(features, tol, minPts) {
  const out = [];
  for (const f of features) for (const poly of polys(f.geometry)) {
    if (!poly[0].some(inRegion)) continue;
    const rings = poly.map((ring) => thin(ring, tol)).filter((ring) => ring.length >= minPts);
    if (!rings.length) continue;
    if (d3.geoArea({ type: 'Polygon', coordinates: [rings[0]] }) > 2 * Math.PI) rings.forEach((x) => x.reverse());
    if (d3.geoArea({ type: 'Polygon', coordinates: [rings[0]] }) > 2 * Math.PI) continue;
    out.push(rings);
  }
  return out;
}

const land50 = W('node_modules/world-atlas/land-50m.json');
const landF = topo.feature(land50, land50.objects.land).features;
const land = packPolys(landF, 0.06, 4);

const lakesG = W('node_modules/@geo-maps/earth-lakes-10km/map.geo.json');
const lakes = packPolys(lakesG.geometries.map((g)=>({geometry:g})), 0.05, 7);

const riversG = W('node_modules/@geo-maps/earth-rivers-10km/map.geo.json');
const rivers = packPolys(riversG.geometries.map((g)=>({geometry:g})), 0.03, 4);

const us = W('node_modules/us-atlas/states-10m.json');
const borders = topo.mesh(us, us.objects.states, (a, b) => a !== b);
const states = borders.coordinates.map((l) => thin(l, 0.08, true)).filter((l) => l.length > 1);

const geo = { land, lakes, rivers, states };
const s = JSON.stringify(geo);
fs.writeFileSync('geo.json', s);
console.log('land', land.length, 'lakes', lakes.length, 'rivers', rivers.length, 'states', states.length, 'bytes', s.length);

// High-detail coast for close-up scenes: clip 10m land to small boxes.
function clipRing(ring, [x0, y0, x1, y1]) {
  let pts = ring;
  const edges = [
    [(p) => p[0] >= x0, (a, b) => [x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0])]],
    [(p) => p[0] <= x1, (a, b) => [x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0])]],
    [(p) => p[1] >= y0, (a, b) => [a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0]],
    [(p) => p[1] <= y1, (a, b) => [a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1]],
  ];
  for (const [inside, cut] of edges) {
    const out = [];
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      if (inside(a)) { out.push(a); if (!inside(b)) out.push(cut(a, b)); }
      else if (inside(b)) out.push(cut(a, b));
    }
    pts = out;
    if (!pts.length) break;
  }
  return pts;
}
const BOXES = [[-78.6, 33.8, -73.8, 39.2], [-83.2, 27.3, -79.3, 31.7]];
const land10 = W('node_modules/world-atlas/land-10m.json');
const l10 = topo.feature(land10, land10.objects.land).features;
const hi = [];
for (const box of BOXES) {
  const pieces = [];
  for (const f of l10) for (const poly of polys(f.geometry)) {
    const ring = poly[0].slice(0, -1);
    const c = clipRing(ring, box);
    if (c.length < 3) continue;
    const t = thin(c.concat([c[0]]), 0.008);
    if (t.length < 4) continue;
    // holes in this region are tiny; skip them
    let rings = [t];
    if (d3.geoArea({ type: 'Polygon', coordinates: rings }) > 2 * Math.PI) rings = [t.slice().reverse()];
    pieces.push(rings);
  }
  hi.push({ box, land: pieces });
}
geo.hi = hi;
const s2 = JSON.stringify(geo);
fs.writeFileSync('geo.json', s2);
console.log('hi pieces', hi.map((h) => h.land.length), 'bytes', s2.length);
