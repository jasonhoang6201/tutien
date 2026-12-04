import Phaser from 'phaser';

// Art tạm sinh bằng code (giống demo/index.html). Khi có sprite thật, thay hàm tạo texture,
// giữ nguyên key và điểm đặt chân (anchor) để scene không phải sửa.

type Ctx = CanvasRenderingContext2D;
const mk = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
function hash2(x: number, y: number) { let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
function vnoise(x: number, y: number) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return lerp(lerp(hash2(xi, yi), hash2(xi + 1, yi), u), lerp(hash2(xi, yi + 1), hash2(xi + 1, yi + 1), u), v);
}
function mulberry32(a: number) { return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** Thêm viền tối 1 px quanh các pixel không trong suốt. */
function outline(src: HTMLCanvasElement): HTMLCanvasElement {
  const W = src.width, H = src.height, d = src.getContext('2d')!.getImageData(0, 0, W, H).data;
  const out = mk(W, H), g = out.getContext('2d')!, img = g.createImageData(W, H), o = img.data;
  const op = (x: number, y: number) => x >= 0 && y >= 0 && x < W && y < H && d[(y * W + x) * 4 + 3]! > 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = (y * W + x) * 4;
    if (d[i + 3]! > 0) { o[i] = d[i]!; o[i + 1] = d[i + 1]!; o[i + 2] = d[i + 2]!; o[i + 3] = d[i + 3]!; }
    else if (op(x - 1, y) || op(x + 1, y) || op(x, y - 1) || op(x, y + 1)) { o[i] = 12; o[i + 1] = 22; o[i + 2] = 20; o[i + 3] = 235; }
  }
  g.putImageData(img, 0, 0); return out;
}

// ---------- nhân vật ----------
const HB = { robe: '#5e4b3c', robe2: '#6d5847', trim: '#a3845f', belt: '#3a2d24', pants: '#3b302a', skin: '#f1c9a0', skinD: '#d6a27a', hair: '#1b1720', hairH: '#3a3242', eye: '#2a1712', ruler: '#18151c', rulerE: '#5a2a24', cape: '#5e4b3c', gold: '#e8c25a', shoe: '#221a16' };
type Pal = typeof HB;
const HERO_PAL: Pal[] = [HB,
  { ...HB, robe: '#211d27', robe2: '#2d2735', trim: '#b8322a', belt: '#b8322a', pants: '#17141b', rulerE: '#8a2a20' },
  { ...HB, robe: '#191620', robe2: '#26202e', trim: '#e0b34a', belt: '#e0b34a', pants: '#121016', rulerE: '#b8322a', cape: '#4a1616' },
  { ...HB, robe: '#efe7d6', robe2: '#ddd2bd', trim: '#e0b34a', belt: '#c9962f', pants: '#9c917e', cape: '#a8291f', rulerE: '#e0b34a' }];

/** face: 0=S 1=SE 2=E 3=NE 4=N 5=NW 6=W 7=SW; step 0..3 khung đi bộ. Chân nhân vật tại (x, y). */
function drawHero(c: Ctx, x: number, y: number, face: number, step: number, tier: number) {
  const mir = face >= 5, f = mir ? 8 - face : face, P = HERO_PAL[tier]!;
  const front = f <= 1, back = f >= 3, side = f === 2, q3 = f === 1 || f === 3;
  const px = (dx: number, dy: number, w: number, h: number, k: keyof Pal) => { c.fillStyle = P[k]; c.fillRect(mir ? x - dx - w : x + dx, y + dy, w, h); };
  const lA = step === 1 ? -1 : 0, lB = step === 3 ? -1 : 0, bob = step === 1 || step === 3 ? -1 : 0;
  if (tier >= 1 && front) px(3, -25 + bob, 2, 9, 'ruler');
  if (tier >= 2 && front) px(-5, -14 + bob, 10, 9, 'cape');
  if (side) { px(-3 + (step === 1 ? -1 : 0), -5, 2, 5, 'pants'); px(1 + (step === 3 ? 1 : 0), -5, 2, 5, 'pants'); px(-3 + (step === 1 ? -1 : 0), -1, 3, 1, 'shoe'); px(1 + (step === 3 ? 1 : 0), -1, 3, 1, 'shoe'); }
  else { px(-3, -5 + lA, 2, 5, 'pants'); px(1, -5 + lB, 2, 5, 'pants'); px(-3, -1 + lA, 2, 1, 'shoe'); px(1, -1 + lB, 2, 1, 'shoe'); }
  const W = side ? 6 : 8, X0 = side ? -3 : -4;
  px(X0, -10 + bob, W, 5, 'robe'); px(X0, -6 + bob, W, 1, 'trim'); px(X0, -15 + bob, W, 5, 'robe2'); px(X0, -11 + bob, W, 1, 'belt');
  if (front) { px(-1, -15 + bob, 2, 2, 'trim'); px(-2, -15 + bob, 1, 1, 'trim'); px(1, -15 + bob, 1, 1, 'trim'); }
  if (side) { const sw = step === 1 ? 1 : step === 3 ? -1 : 0; px(-1 + sw, -14 + bob, 2, 5, 'robe'); px(-1 + sw, -10 + bob, 2, 1, 'skin'); }
  else if (q3) { px(4, -14 + bob, 2, 5, 'robe'); px(4, -10 + bob, 2, 1, 'skin'); px(-5, -14 + bob, 1, 4, 'robe'); }
  else { px(-6, -14 + bob, 2, 5, 'robe'); px(4, -14 + bob, 2, 5, 'robe'); px(-6, -10 + bob, 2, 1, 'skin'); px(4, -10 + bob, 2, 1, 'skin'); }
  if (tier >= 2 && back) { px(-5, -15 + bob, 10, 11, 'cape'); px(-5, -5 + bob, 10, 1, 'trim'); }
  px(-3, -22 + bob, 6, 7, 'skin'); if (front) px(2, -22 + bob, 1, 7, 'skinD');
  px(-4, -24 + bob, 8, 3, 'hair'); px(-3, -25 + bob, 1, 1, 'hair'); px(0, -26 + bob, 1, 2, 'hair'); px(2, -25 + bob, 1, 1, 'hair'); px(-1, -24 + bob, 2, 1, 'hairH');
  if (front) {
    px(-4, -21 + bob, 1, 3, 'hair'); px(3, -21 + bob, 1, 3, 'hair'); px(-3, -21 + bob, 2, 1, 'hair'); px(1, -21 + bob, 2, 1, 'hair');
    if (f === 0) { px(-2, -18 + bob, 1, 1, 'eye'); px(1, -18 + bob, 1, 1, 'eye'); } else { px(-1, -18 + bob, 1, 1, 'eye'); px(2, -18 + bob, 1, 1, 'eye'); }
  } else if (side) { px(-4, -22 + bob, 4, 5, 'hair'); px(-3, -17 + bob, 2, 1, 'hair'); px(1, -18 + bob, 1, 1, 'eye'); px(2, -21 + bob, 1, 1, 'hair'); }
  else { px(-4, -22 + bob, 8, 6, 'hair'); px(-3, -16 + bob, 6, 1, 'hair'); }
  if (tier >= 2) { if (back) px(-2, -16 + bob, 4, 6, 'hair'); else if (side) px(-5, -19 + bob, 2, 6, 'hair'); }
  if (tier >= 3) { px(-1, -27 + bob, 2, 1, 'gold'); px(-2, -26 + bob, 4, 1, 'gold'); }
  if (tier >= 1 && back) { px(-1, -26 + bob, 3, 17, 'ruler'); px(-1, -26 + bob, 1, 17, 'rulerE'); }
  if (tier >= 1 && side) { px(-5, -24 + bob, 2, 15, 'ruler'); px(-5, -24 + bob, 1, 15, 'rulerE'); }
}

// ---------- quái (vẽ hướng phải; trái thì lật sprite) ----------
export const ENEMY_FRAMES: Record<string, number> = { lang: 2, xa: 8, thach: 2, buc: 4 };
export const ENEMY_FPS: Record<string, number> = { lang: 10, xa: 10, thach: 5, buc: 14 };
function drawEnemy(c: Ctx, type: string, x: number, y: number, fr: number) {
  const px = (dx: number, dy: number, w: number, h: number, col: string) => { c.fillStyle = col; c.fillRect(x + dx, y + dy, w, h); };
  if (type === 'lang') {
    const st = fr % 2;
    px(-6, -7, 11, 4, '#6d7079'); px(-6, -8, 9, 1, '#4a4c55'); px(-6, -3, 11, 1, '#55575f'); px(4, -10, 4, 4, '#7a7d86'); px(7, -8, 2, 2, '#5f626b'); px(5, -11, 1, 1, '#4a4c55'); px(7, -11, 1, 1, '#4a4c55');
    px(6, -9, 1, 1, '#ff4a3d'); px(-8, -8 + st, 3, 1, '#55575f'); px(-5, -3, 1, 3 - st, '#3d3f47'); px(-2, -3, 1, 2 + st, '#3d3f47'); px(1, -3, 1, 3 - st, '#3d3f47'); px(3, -3, 1, 2 + st, '#3d3f47'); px(-4, -7, 6, 1, '#9ca0aa');
  } else if (type === 'xa') {
    const a = fr / 8 * Math.PI * 2;
    for (let i = 0; i < 6; i++) { const sx = -6 + i * 2, sy = -3 + Math.round(Math.sin(a + i * 1.1) * 1.5); px(sx, sy - 2, 3, 3, i % 2 ? '#2f8f8a' : '#267571'); px(sx, sy, 3, 1, '#8fd1b5'); }
    px(6, -6, 3, 3, '#1f6e6a'); px(8, -5, 1, 1, '#f2d16b');
  } else if (type === 'thach') {
    const st = fr % 2;
    px(-7, -12, 14, 9, '#6e6154'); px(-7, -13, 12, 2, '#5d7f45'); px(-5, -14, 6, 1, '#6f9a52'); px(-7, -4, 14, 1, '#4e443b'); px(-6, -3, 3, 3 - st, '#4e443b'); px(3, -3, 3, 2 + st, '#4e443b');
    px(4, -10, 3, 1, '#ff9a4a'); px(-3, -8, 1, 3, '#e0782f'); px(0, -7, 2, 1, '#e0782f'); px(-7, -12, 1, 8, '#857565');
  } else {
    const fl = fr % 2, h = -14 + (fr >= 2 ? 1 : -1);
    px(-2, h, 4, 4, '#3a1420'); px(-1, h + 1, 1, 1, '#ff5a5a'); px(1, h + 1, 1, 1, '#ff5a5a');
    if (fl) { px(-7, h - 2, 5, 2, '#8a1f2e'); px(2, h - 2, 5, 2, '#8a1f2e'); px(-8, h - 3, 2, 1, '#6a1522'); px(6, h - 3, 2, 1, '#6a1522'); }
    else { px(-7, h + 1, 5, 2, '#8a1f2e'); px(2, h + 1, 5, 2, '#8a1f2e'); px(-8, h + 3, 2, 1, '#6a1522'); px(6, h + 3, 2, 1, '#6a1522'); }
  }
}

// ---------- môi trường ----------
const GRASS = ['#1c3832', '#264d40', '#33634b', '#467b53', '#66975c'];
const STONE = ['#5f6866', '#6d7773', '#7d8882', '#919b93'];
const TREE_PAL = ['#11241f', '#19372d', '#244e3b', '#336847', '#4b8450', '#6fa25f'];

function grassTile(N: number) {
  const c = mk(N, N), g = c.getContext('2d')!, img = g.createImageData(N, N), d = img.data;
  // noise tuần hoàn để lát liền mạch
  const pn = (x: number, y: number, P: number) => { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf); const h = (a: number, b: number) => hash2(((a % P) + P) % P, ((b % P) + P) % P); return lerp(lerp(h(xi, yi), h(xi + 1, yi), u), lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v); };
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = pn(x / 32, y / 32, N / 32) * 0.55 + pn(x / 8, y / 8, N / 8) * 0.3 + (hash2(x, y) - 0.5) * 0.32 - 0.05;
    const n = parseInt(GRASS[clamp((v * 5) | 0, 0, 4)]!.slice(1), 16), i = (y * N + x) * 4;
    d[i] = n >> 16 & 255; d[i + 1] = n >> 8 & 255; d[i + 2] = n & 255; d[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const r = mulberry32(5);
  for (let k = 0; k < N * N / 90; k++) { const x = (r() * N) | 0, y = (r() * N) | 0; g.fillStyle = '#2a4f3c'; g.fillRect(x, y + 2, 3, 1); g.fillStyle = '#78a85b'; g.fillRect(x, y, 1, 2); g.fillRect(x + 2, y, 1, 2); g.fillStyle = '#93c26c'; g.fillRect(x + 1, y - 1, 1, 3); }
  const FL = ['#f2d16b', '#f0a3b5', '#f4efe1', '#b79be0'];
  for (let k = 0; k < N * N / 700; k++) { const x = (r() * N) | 0, y = (r() * N) | 0; g.fillStyle = FL[(r() * 4) | 0]!; g.fillRect(x, y, 1, 1); }
  return c;
}
function plaza(R: number) {
  const S = R * 2 + 8, c = mk(S, S), g = c.getContext('2d')!, img = g.createImageData(S, S), d = img.data, cx = S / 2, cy = S / 2, SC = 9;
  for (let py = 0; py < S; py++) for (let px = 0; px < S; px++) {
    const n = vnoise(px / 14, py / 14); if (Math.hypot(px - cx, py - cy) > R + (n - 0.5) * 10) continue;
    const gx0 = Math.floor(px / SC), gy0 = Math.floor(py / SC); let d1 = 1e9, d2 = 1e9, ox = 0, oy = 0, ow = 0;
    for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) { const gx = gx0 + k, gy = gy0 + j, sx = (gx + 0.15 + hash2(gx, gy) * 0.7) * SC, sy = (gy + 0.15 + hash2(gx + 917, gy - 31) * 0.7) * SC, dd = Math.hypot(px - sx, py - sy); if (dd < d1) { d2 = d1; d1 = dd; ox = sx; oy = sy; ow = hash2(gx * 3, gy * 7); } else if (dd < d2) d2 = dd; }
    const col = d2 - d1 < 1.25 ? '#3b4542' : STONE[clamp((ow * 2.2 + ((oy - py) / 5) * 0.9 + ((ox - px) / 5) * 0.4 + (hash2(px, py) - 0.5) * 0.35 + 0.6) | 0, 0, 3)]!;
    const n2 = parseInt(col.slice(1), 16), i = (py * S + px) * 4; d[i] = n2 >> 16 & 255; d[i + 1] = n2 >> 8 & 255; d[i + 2] = n2 & 255; d[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const dot = (x: number, y: number, col: string) => { g.fillStyle = col; g.fillRect(Math.round(x), Math.round(y), 1, 1); };
  for (let a = 0; a < Math.PI * 2; a += 0.012) { dot(cx + Math.cos(a) * 38, cy + Math.sin(a) * 38 * 0.62, '#d8d1c1'); dot(cx + Math.cos(a) * 28, cy + Math.sin(a) * 28 * 0.62, '#cfc7b6'); }
  for (let k = 0; k < 6; k++) { const a1 = k * Math.PI / 3, a2 = a1 + Math.PI * 2 / 3; for (let s = 0; s <= 1; s += 0.01) dot(lerp(cx + Math.cos(a1) * 28, cx + Math.cos(a2) * 28, s), lerp(cy + Math.sin(a1) * 17.4, cy + Math.sin(a2) * 17.4, s), '#c2baa8'); }
  return c;
}
function tree(v: number) {
  const W = 36, H = 46, c = mk(W, H), g = c.getContext('2d')!, img = g.createImageData(W, H), d = img.data, r = mulberry32(77 + v * 13);
  const blobs: { x: number; y: number; rad: number }[] = []; for (let k = 0; k < 6; k++) blobs.push({ x: 18 + (r() - 0.5) * 15, y: 17 + (r() - 0.5) * 12 - (k === 0 ? 5 : 0), rad: 7.5 + r() * 5 });
  const set = (x: number, y: number, hex: string) => { const i = (y * W + x) * 4, n = parseInt(hex.slice(1), 16); d[i] = n >> 16 & 255; d[i + 1] = n >> 8 & 255; d[i + 2] = n & 255; d[i + 3] = 255; };
  for (let y = 28; y < H; y++) for (let x = 15; x < 21; x++) { if (x === 15 && y <= 41) continue; set(x, y, x < 17 ? '#6b4a32' : x > 19 ? '#33231a' : '#4a3324'); }
  for (let y = 0; y < 34; y++) for (let x = 0; x < W; x++) {
    let best: (typeof blobs)[0] | null = null, bv = -1;
    for (const b of blobs) { const q = 1 - Math.hypot(x - b.x, y - b.y) / (b.rad + (vnoise(x * 0.5 + v * 9, y * 0.5) - 0.5) * 2.2); if (q > bv) { bv = q; best = b; } }
    if (bv <= 0 || !best) continue;
    const nx = (x - best.x) / best.rad, ny = (y - best.y) / best.rad, l = -0.55 * nx - 0.75 * ny + (1 - (nx * nx + ny * ny)) * 0.35 + (hash2(x + v * 50, y) - 0.5) * 0.45;
    set(x, y, TREE_PAL[clamp(Math.round(l * 2.2 + 2.6), 1, 5)]!);
  }
  g.putImageData(img, 0, 0); return outline(c);
}
function lantern() {
  const c = mk(10, 22), g = c.getContext('2d')!, f = (x: number, y: number, w: number, h: number, col: string) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
  f(1, 19, 8, 3, '#6f6a60'); f(2, 19, 6, 1, '#8b8578'); f(3, 10, 4, 9, '#9d978a'); f(3, 10, 1, 9, '#b5afa1'); f(6, 10, 1, 9, '#7a7468');
  f(1, 4, 8, 6, '#b9b2a3'); f(3, 5, 4, 3, '#ffe9a8'); f(2, 9, 6, 1, '#7a7468'); f(0, 2, 10, 2, '#6f6a60'); f(2, 1, 6, 1, '#857f73'); f(4, 0, 2, 1, '#6f6a60');
  return outline(c);
}
function crystal() {
  const c = mk(9, 22), g = c.getContext('2d')!, f = (x: number, y: number, w: number, h: number, col: string) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
  f(1, 5, 7, 12, '#e8d9a0'); f(2, 2, 5, 3, '#e8d9a0'); f(3, 0, 3, 2, '#e8d9a0'); f(2, 17, 5, 2, '#e8d9a0'); f(2, 4, 2, 8, '#fff7da'); f(6, 7, 2, 10, '#b9a86e');
  return outline(c);
}

// ---------- texture hiệu ứng (lọc mượt, không pixel) ----------
function radial(size: number, stops: [number, string][]) {
  const c = mk(size, size), g = c.getContext('2d')!, gr = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [o, col] of stops) gr.addColorStop(o, col); g.fillStyle = gr; g.fillRect(0, 0, size, size); return c;
}

/** Tạo mọi texture tạm. Texture pixel dùng lọc NEAREST, texture hiệu ứng dùng LINEAR. */
export function buildTextures(scene: Phaser.Scene) {
  const T = scene.textures;
  const addPixel = (key: string, c: HTMLCanvasElement) => { if (T.exists(key)) return; T.addCanvas(key, c)!.setFilter(Phaser.Textures.FilterMode.NEAREST); };
  const addSmooth = (key: string, c: HTMLCanvasElement) => { if (T.exists(key)) return; T.addCanvas(key, c)!.setFilter(Phaser.Textures.FilterMode.LINEAR); };
  for (let tier = 0; tier < 4; tier++) for (let face = 0; face < 8; face++) for (let step = 0; step < 4; step++) {
    const c = mk(22, 34); drawHero(c.getContext('2d')!, 11, 31, face, step, tier); addPixel(`hero-${tier}-${face}-${step}`, outline(c));
  }
  for (const type of Object.keys(ENEMY_FRAMES)) for (let fr = 0; fr < ENEMY_FRAMES[type]!; fr++) {
    const c = mk(26, 30); drawEnemy(c.getContext('2d')!, type, 13, 26, fr); addPixel(`en-${type}-${fr}`, outline(c));
  }
  addPixel('grass', grassTile(256)); addPixel('plaza', plaza(104));
  for (let v = 0; v < 3; v++) addPixel(`tree-${v}`, tree(v));
  addPixel('lantern', lantern()); addPixel('crystal', crystal());
  addSmooth('glow', radial(64, [[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.75)'], [0.5, 'rgba(255,255,255,0.22)'], [1, 'rgba(255,255,255,0)']]));
  addSmooth('soft', radial(64, [[0, 'rgba(255,255,255,0.9)'], [1, 'rgba(255,255,255,0)']]));
  addSmooth('shadow', radial(32, [[0, 'rgba(5,14,12,0.55)'], [0.7, 'rgba(5,14,12,0.3)'], [1, 'rgba(5,14,12,0)']]));
  const sp = mk(24, 4), sg = sp.getContext('2d')!, lg = sg.createLinearGradient(0, 0, 24, 0); lg.addColorStop(0, 'rgba(255,255,255,0)'); lg.addColorStop(1, 'rgba(255,255,255,1)'); sg.fillStyle = lg; sg.fillRect(0, 1, 24, 2); addSmooth('spark', sp);
  const pe = mk(32, 14), pg = pe.getContext('2d')!; pg.fillStyle = '#fff'; pg.beginPath(); pg.ellipse(16, 7, 15, 6, 0, 0, Math.PI * 2); pg.fill(); addSmooth('petal', pe);
}

/** Đổi góc nhìn (radian) sang chỉ số hướng 0..7 của sprite. */
const FACE_OF_OCT = [2, 1, 0, 7, 6, 5, 4, 3];
export function faceIndex(angle: number) { return FACE_OF_OCT[(Math.round(angle / (Math.PI / 4)) + 8) % 8]!; }
