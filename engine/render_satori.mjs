// zografee engine — generalized Satori renderer (text/layout-led route).
// Usage: node render_satori.mjs <layout.json> <out.png>
//
// layout.json schema (all coords in design px; absolutely positioned):
// {
//   "width": 1200, "height": 1697, "scaleWidth": 2400, "bg": "#000000",
//   "fontsDir": "fonts",
//   "fonts": [ {"family":"Space Grotesk","file":"SpaceGrotesk-700.woff","weight":700} ],
//   "elements": [
//     {"type":"image","src":"assets/bg.png","x":0,"y":0,"w":1200,"h":1697,"objectFit":"cover","opacity":1},
//     {"type":"text","x":0,"y":540,"w":1200,"align":"center","font":"Space Grotesk",
//      "weight":700,"size":250,"color":"#fff","lineHeight":0.88,"letterSpacing":-8,
//      "shadow":"0 6px 34px rgba(0,0,0,0.55)","lines":["AI","Workshop."]}
//   ]
// }
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import satori from 'satori';
import { Resvg } from '@resvg/resvg-js';

const layoutPath = process.argv[2];
const outPath = process.argv[3] || 'out.png';
const L = JSON.parse(readFileSync(layoutPath, 'utf8'));
const baseDir = dirname(layoutPath);
const abs = (p) => (p.startsWith('/') ? p : join(baseDir, p));
const dataURI = (p) => 'data:image/png;base64,' + readFileSync(abs(p)).toString('base64');

const fonts = (L.fonts || []).map((f) => ({
  name: f.family, weight: f.weight || 400, style: f.style || 'normal',
  data: readFileSync(abs(join(L.fontsDir || '.', f.file))),
}));

const el = (type, style, children) => ({ type, props: { style, ...(children !== undefined ? { children } : {}) } });

function textNode(e) {
  const base = {
    fontFamily: e.font, fontWeight: e.weight || 400, fontSize: e.size || 40,
    fontStyle: e.fontStyle || 'normal',
    color: e.color || '#000', lineHeight: e.lineHeight || 1.1,
    letterSpacing: e.letterSpacing || 0, ...(e.shadow ? { textShadow: e.shadow } : {}),
    ...(e.strokeWidth ? { WebkitTextStrokeWidth: e.strokeWidth, WebkitTextStrokeColor: e.strokeColor || '#ffffff' } : {}),
  };
  const lines = e.lines || [e.text || ''];
  if (lines.length === 1) {
    return el('div', {
      position: 'absolute', top: e.y, left: e.x || 0, width: e.w || L.width,
      display: 'flex', justifyContent: e.align === 'center' ? 'center' : e.align === 'right' ? 'flex-end' : 'flex-start',
      ...base,
    }, lines[0]);
  }
  return el('div', {
    position: 'absolute', top: e.y, left: e.x || 0, width: e.w || L.width,
    display: 'flex', flexDirection: 'column',
    alignItems: e.align === 'center' ? 'center' : e.align === 'right' ? 'flex-end' : 'flex-start',
  }, lines.map((ln) => el('div', base, ln)));
}

function imageNode(e) {
  return {
    type: 'img',
    props: {
      src: dataURI(e.src), width: e.w || L.width, height: e.h || L.height,
      style: { position: 'absolute', top: e.y || 0, left: e.x || 0,
               objectFit: e.objectFit || 'cover', ...(e.opacity != null ? { opacity: e.opacity } : {}) },
    },
  };
}

function rectNode(e) {
  // thin hairline rules, filled boxes, rotated diagonal rules
  return el('div', {
    position: 'absolute', top: e.y, left: e.x, width: e.w, height: e.h,
    backgroundColor: e.color || '#111111',
    ...(e.rotate ? { transform: `rotate(${e.rotate}deg)` } : {}),
  });
}
const children = (L.elements || []).map((e) =>
  e.type === 'image' ? imageNode(e) : e.type === 'rect' ? rectNode(e) : textNode(e));
const tree = el('div', {
  width: L.width, height: L.height, display: 'flex', position: 'relative',
  backgroundColor: L.bg || '#ffffff', overflow: 'hidden',
  ...(L.bgGradient ? { backgroundImage: L.bgGradient } : {}),
}, children);

const svg = await satori(tree, { width: L.width, height: L.height, fonts });
const png = new Resvg(svg, {
  fitTo: { mode: 'width', value: L.scaleWidth || L.width * 2 },
  font: { loadSystemFonts: false },
}).render().asPng();
mkdirSync(dirname(outPath), { recursive: true });
writeFileSync(outPath, png);
console.log('wrote', outPath, png.length, 'bytes');
