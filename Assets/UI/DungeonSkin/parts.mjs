// Dungeon in-run UI theme parts (vector source).
// Every stretchable part is authored for 9-slice: edge bands are uniform along
// their stretch axis and all non-uniform detail (rivets, moss, gloss ends)
// stays inside the corner slices. `slice` = [top, right, bottom, left] in px.

export const THEMES = {
  forest: {
    id: 'forest',
    danger: ['#ec8a6c', '#c44c33', '#8e2e1f', '#5f1b12'],
    dangerInk: '#3d0f08',
    gold: ['#fff4b4', '#ffd44c', '#f1aa1d', '#a96b0c'],
    hp: ['#9cf07a', '#3fbf5a', '#21813a'],
    textGold: '#ffd776',
    themeId: 'FOREST',
    label: '숲 · 청동',
    outline: '#0a1213',
    metal: ['#f3dc9c','#c99d55','#8d6631','#573a17'],
    patina: '#62ad9e',
    patinaDark: '#2e6a60',
    fill: ['#26423f','#1a2f2f'],
    well: ['#0c1819','#122223'],
    text: '#f6eed6',
    textSub: '#a8c3bb',
    textDim: '#7d938e',
    primary: ['#bde873','#74b742','#428429','#295a1a'],
    primaryInk: '#1d4311',
    secondary: ['#61948d','#3d6964','#2b4e4a','#1d3633'],
    secondaryInk: '#10211f',
    disabled: ['#7d8786','#5e6766','#485150','#363c3b'],
    deco: 'none',
    backdrop: '../../MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/forest/10_soft_patchwork.png',
    dungeonName: '초록 이끼 숲',
    pageBg: '#0b1314',
  },
  snow: {
    id: 'snow',
    danger: ['#ec8a6c', '#c44c33', '#8e2e1f', '#5f1b12'],
    dangerInk: '#3d0f08',
    gold: ['#fff4b4', '#ffd44c', '#f1aa1d', '#a96b0c'],
    hp: ['#9cf07a', '#3fbf5a', '#21813a'],
    textGold: '#ffd776',
    themeId: 'SNOW',
    label: '설원 · 서리강철',
    outline: '#0a1520',
    metal: ['#ffffff','#d3e9f7','#8fb6d1','#527895'],
    patina: '#bfeaff',
    patinaDark: '#6aa6c7',
    fill: ['#21405e','#162c44'],
    well: ['#0c1826','#112238'],
    text: '#f2f8ff',
    textSub: '#a9c5de',
    textDim: '#7d93a8',
    primary: ['#c6f1ff','#5fc6f3','#2b87cb','#1a5a92'],
    primaryInk: '#0d3157',
    secondary: ['#7397b9','#4c7196','#37577d','#26405e'],
    secondaryInk: '#0c1a2a',
    disabled: ['#7f8992','#606a74','#4a535c','#373e45'],
    deco: 'snow',
    backdrop: '../../MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/snow/03_rock_pockets.png',
    dungeonName: '얼어붙은 설원',
    pageBg: '#0a121c',
  },
  ruins: {
    id: 'ruins',
    danger: ['#ec8a6c', '#c44c33', '#8e2e1f', '#5f1b12'],
    dangerInk: '#3d0f08',
    gold: ['#fff4b4', '#ffd44c', '#f1aa1d', '#a96b0c'],
    hp: ['#9cf07a', '#3fbf5a', '#21813a'],
    textGold: '#ffd776',
    themeId: 'RUINS',
    label: '유적 · 고대석판',
    outline: '#0f0e14',
    metal: ['#fff2c8','#dcbd73','#9e7d3a','#5f4920'],
    patina: '#a9b8ff',
    patinaDark: '#5b66b8',
    fill: ['#3a3846','#272632'],
    well: ['#121119','#1a1924'],
    text: '#f4efe4',
    textSub: '#bdb6c9',
    textDim: '#8a849a',
    primary: ['#e2c6ff','#a477e6','#7049b3','#472d7a'],
    primaryInk: '#2c1652',
    secondary: ['#7c7891','#5a566e','#433f56','#2f2c3f'],
    secondaryInk: '#16141f',
    disabled: ['#85838c','#66646d','#4e4c55','#3a3940'],
    deco: 'none',
    backdrop: '../../MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/ruins/05_marble_cells.png',
    dungeonName: '잊혀진 유적',
    pageBg: '#0e0d13',
  },
  lava: {
    id: 'lava',
    danger: ['#ec8a6c', '#c44c33', '#8e2e1f', '#5f1b12'],
    dangerInk: '#3d0f08',
    gold: ['#fff4b4', '#ffd44c', '#f1aa1d', '#a96b0c'],
    hp: ['#9cf07a', '#3fbf5a', '#21813a'],
    textGold: '#ffd776',
    themeId: 'LAVA',
    label: '용암 · 흑철',
    outline: '#120806',
    metal: ['#ffd6a8','#cf8247','#86441f','#4a200c'],
    patina: '#ff9a4a',
    patinaDark: '#b4471a',
    fill: ['#3b2622','#271815'],
    well: ['#140a08','#1d100d'],
    text: '#fff0e2',
    textSub: '#d6b3a3',
    textDim: '#9a7b6f',
    primary: ['#ffd27a','#ff8a2c','#d4521a','#8e2c0c'],
    primaryInk: '#4a1504',
    secondary: ['#8a5f55','#66423a','#4d302a','#36201c'],
    secondaryInk: '#1c0d0a',
    disabled: ['#8a7f7c','#6b605d','#524846','#3d3533'],
    deco: 'ember',
    backdrop: '../../MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/volcano/06_solid_vents.png',
    dungeonName: '불타는 화산',
    pageBg: '#120a08',
  },
  canyon: {
    id: 'canyon',
    danger: ['#ec8a6c', '#c44c33', '#8e2e1f', '#5f1b12'],
    dangerInk: '#3d0f08',
    gold: ['#fff4b4', '#ffd44c', '#f1aa1d', '#a96b0c'],
    hp: ['#9cf07a', '#3fbf5a', '#21813a'],
    textGold: '#ffd776',
    themeId: 'CANYON',
    label: '협곡 · 테라코타',
    outline: '#140c0a',
    metal: ['#ffe1c2','#dd9562','#9e5732','#5c2f19'],
    patina: '#5fd3c6',
    patinaDark: '#2b8f86',
    fill: ['#3c2c2a','#2a1f1d'],
    well: ['#130d0c','#1b1312'],
    text: '#fff3e6',
    textSub: '#d8bfae',
    textDim: '#9c8576',
    primary: ['#a8f2e6','#3fc4b4','#21877c','#135a52'],
    primaryInk: '#073b36',
    secondary: ['#8f6c5b','#6b4d40','#513a30','#392822'],
    secondaryInk: '#1c110d',
    disabled: ['#8d8380','#6d6462','#544c4a','#3e3836'],
    deco: 'none',
    backdrop: '../../MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/canyon/10_soft_terraces.png',
    dungeonName: '붉은 협곡',
    pageBg: '#130d0b',
  },
};
THEMES.moss = THEMES.forest;
THEMES.frost = THEMES.snow;

const svg = (w, h, body) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${body}</svg>`;

const vgrad = (id, stops) =>
  `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${stops
    .map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`)
    .join('')}</linearGradient>`;

const rivetGrad = (t) =>
  `<radialGradient id="rv" cx="0.35" cy="0.3" r="0.75"><stop offset="0" stop-color="${t.metal[0]}"/><stop offset="0.5" stop-color="${t.metal[1]}"/><stop offset="1" stop-color="${t.metal[3]}"/></radialGradient>`;

const rivet = (t, x, y, r = 3.6) =>
  `<circle cx="${x}" cy="${y + 0.8}" r="${r}" fill="${t.outline}" opacity="0.7"/><circle cx="${x}" cy="${y}" r="${r}" fill="url(#rv)" stroke="${t.outline}" stroke-width="1"/>`;

// --- corner decorations (always inside the corner slice) ---------------------
function mossClump(x, y, s = 1, flip = false) {
  const k = flip ? -1 : 1;
  const P = (dx, dy) => `${x + dx * s * k},${y + dy * s}`;
  const c = (dx, dy, r, f) => `<circle cx="${x + dx * s * k}" cy="${y + dy * s}" r="${r * s}" fill="${f}"/>`;
  return [
    c(0, 3, 7.5, '#1e3d17'), c(9, 2, 6.5, '#1e3d17'), c(17, 4, 5, '#1e3d17'), c(-6, 6, 4.5, '#1e3d17'),
    c(0, 1.5, 6.5, '#3f7a2c'), c(9, 0.5, 5.5, '#4a8a33'), c(16.5, 2.5, 4, '#3f7a2c'), c(-6, 5, 3.6, '#3f7a2c'),
    c(-1.5, -0.5, 3.6, '#79b648'), c(8, -1.5, 3.2, '#8cc657'), c(15.5, 1, 2.2, '#79b648'),
    c(-2.5, -1.8, 1.4, '#c8ec8b'), c(7, -3, 1.2, '#d6f39c'),
    `<path d="M${P(20, 5)} q${4 * s * k},${5 * s} ${1 * s * k},${11 * s}" stroke="#2f5f22" stroke-width="${1.6 * s}" fill="none" stroke-linecap="round"/>`,
    `<circle cx="${x + 21 * s * k}" cy="${y + 16 * s}" r="${1.8 * s}" fill="#5c9a3a"/>`,
  ].join('');
}

function snowCap(x, y, w, s = 1, flip = false) {
  const k = flip ? -1 : 1;
  const X = (dx) => x + dx * s * k;
  return [
    `<path d="M${X(-4)} ${y + 4} q${2 * k} -8 ${10 * k} -7 q${6 * k} -4 ${12 * k} 0 q${6 * k} -1 ${w * k - 18 * k} 4 q0 5 -${4 * k} 6 l-${(w - 4) * k} 0 q-${4 * k} 0 -${4 * k} -3z" fill="#e8f6ff" stroke="#9cc6e0" stroke-width="1"/>`,
    `<path d="M${X(2)} ${y + 1} q${6 * k} -5 ${12 * k} -2" stroke="#ffffff" stroke-width="1.6" fill="none" stroke-linecap="round"/>`,
    `<path d="M${X(4)} ${y + 6} l${2 * k} 9 l${2 * k} -9z" fill="#dff3ff" stroke="#9cc6e0" stroke-width="0.8"/>`,
    `<path d="M${X(12)} ${y + 6} l${1.5 * k} 6 l${1.5 * k} -6z" fill="#dff3ff" stroke="#9cc6e0" stroke-width="0.8"/>`,
  ].join('');
}

// --- panel frame ------------------------------------------------------------
// 136x136, slice 44. Thick bevelled band (gradients along an edge are safe to
// stretch; only discrete details are confined to the corners), patina groove,
// L-bracket corner plates with rivets, and theme decoration on the corners.
export function panel(t, { deco = true, scale = 1, window = false } = {}) {
  const W = 136, H = 136, B = 13; // B = metal band width
  const out = panelBody(t, { deco, W, H, B, window });
  const k = scale;
  return {
    w: W * k, h: H * k, slice: out.slice.map((v) => Math.round(v * k)),
    svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${W * k}" height="${H * k}" viewBox="0 0 ${W} ${H}">${out.body}</svg>`,
  };
}

// Tileable material noise for panel interiors (MSW: SpriteGUIRenderer Type=Tiled).
export function noiseTile(t, size = 160) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}">
  <filter id="n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="3" stitchTiles="stitch" seed="7"/>
  <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.4 -0.62"/></filter>
  <filter id="d" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" stitchTiles="stitch" seed="3"/>
  <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1.6 -0.75"/></filter>
  <rect width="${size}" height="${size}" filter="url(#d)" opacity="0.5"/>
  <rect width="${size}" height="${size}" filter="url(#n)" opacity="0.10"/></svg>`;
}

function panelBody(t, { deco, W, H, B, window }) {
  const bracket = (x, y, sx, sy) => {
    const p = (dx, dy) => `${x + dx * sx},${y + dy * sy}`;
    return `<path d="M${p(0, 0)} L${p(30, 0)} L${p(30, 9)} L${p(9, 9)} L${p(9, 30)} L${p(0, 30)} Z" fill="url(#br)" stroke="${t.outline}" stroke-width="1.6" stroke-linejoin="round"/>
    <path d="M${p(2.5, 2.5)} L${p(27, 2.5)}" stroke="#fff" stroke-opacity="0.5" stroke-width="1.2"/>` + rivet(t, x + 6 * sx, y + 6 * sy, 3.6);
  };
  let decoSvg = '';
  if (deco && t.deco === 'snow') decoSvg = snowCap(4, 6, 40, 1) + snowCap(W - 4, 6, 34, 1, true);
  if (deco && t.deco === 'ember') decoSvg = emberCrack(6, 6, false) + emberCrack(W - 6, H - 8, true);
  const body = `<defs>
    <linearGradient id="mt" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${t.metal[0]}"/><stop offset="0.3" stop-color="${t.metal[1]}"/><stop offset="0.7" stop-color="${t.metal[2]}"/><stop offset="1" stop-color="${t.metal[3]}"/></linearGradient>
    ${vgrad('br', [[0, t.metal[0]], [0.5, t.metal[1]], [1, t.metal[2]]])}${vgrad('fl', [[0, t.fill[0]], [1, t.fill[1]]])}${rivetGrad(t)}
    <mask id="win"><rect width="${W}" height="${H}" fill="#fff"/><rect x="${B + 3}" y="${B + 3}" width="${W - 2 * B - 6}" height="${H - 2 * B - 8}" rx="4" fill="#000"/></mask></defs>
  <g ${window ? 'mask="url(#win)"' : ""}>
  <rect x="1" y="2" width="${W - 2}" height="${H - 2}" rx="14" fill="#000" opacity="0.4"/>
  <rect x="1" y="1" width="${W - 2}" height="${H - 3}" rx="14" fill="${t.outline}"/>
  <rect x="3" y="3" width="${W - 6}" height="${H - 7}" rx="12" fill="url(#mt)"/>
  <rect x="4.5" y="4.5" width="${W - 9}" height="${H - 10}" rx="11" fill="none" stroke="#fff" stroke-opacity="0.35" stroke-width="1.2"/>
  <rect x="${B - 1}" y="${B - 1}" width="${W - 2 * B + 2}" height="${H - 2 * B}" rx="6" fill="none" stroke="#000" stroke-opacity="0.35" stroke-width="2"/>
  <rect x="${B}" y="${B}" width="${W - 2 * B}" height="${H - 2 * B - 2}" rx="6" fill="${t.outline}"/>
  <rect x="${B + 1.5}" y="${B + 1.5}" width="${W - 2 * B - 3}" height="${H - 2 * B - 5}" rx="5" fill="none" stroke="${t.patina}" stroke-width="1.8" opacity="0.9"/></g>
  ${window ? "" : `<rect x="${B + 3}" y="${B + 3}" width="${W - 2 * B - 6}" height="${H - 2 * B - 8}" rx="4" fill="url(#fl)"/>
  <rect x="${B + 3}" y="${B + 3}" width="${W - 2 * B - 6}" height="2" fill="#fff" opacity="0.08"/>`}
  ${decoSvg}`;
  return { slice: [44, 44, 44, 44], body };
}

// Glowing magma crack running out of a corner (lava theme). Stays inside the corner slice.
function emberCrack(x, y, flip) {
  const k = flip ? -1 : 1;
  const P = (dx, dy) => `${x + dx * k},${y + dy * k}`;
  const path = `M${P(0, 3)} L${P(9, 5)} L${P(14, 2)} L${P(24, 6)} L${P(30, 3)} M${P(3, 0)} L${P(5, 9)} L${P(2, 15)} L${P(6, 24)}`;
  return `<path d="${path}" stroke="#ff6a1a" stroke-opacity="0.35" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="${path}" stroke="#ffb347" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="${path}" stroke="#fff3c4" stroke-width="0.9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="${x + 10 * k}" cy="${y + 10 * k}" r="1.6" fill="#ffd27a"/><circle cx="${x + 18 * k}" cy="${y + 12 * k}" r="1.1" fill="#ff9a4a"/>`;
}

// Moss draped over a corner: a horizontal run of clumps with hanging strands.
function mossDrape(x, y, s = 1, flip = false) {
  const k = flip ? -1 : 1;
  const X = (dx) => x + dx * s * k, Y = (dy) => y + dy * s;
  const blob = (dx, dy, r, f) => `<circle cx="${X(dx)}" cy="${Y(dy)}" r="${r * s}" fill="${f}"/>`;
  const strand = (dx, len) => `<path d="M${X(dx)} ${Y(2)} q${2 * s * k} ${len * 0.5 * s} ${-1 * s * k} ${len * s}" stroke="#2f5f22" stroke-width="${2.2 * s}" fill="none" stroke-linecap="round"/><circle cx="${X(dx - 1)}" cy="${Y(2 + len)}" r="${2.2 * s}" fill="#4f8a35"/>`;
  return [
    strand(6, 16), strand(16, 10), strand(27, 7),
    blob(0, 4, 9, '#1c3a15'), blob(11, 2, 8, '#1c3a15'), blob(22, 3, 7, '#1c3a15'), blob(31, 4, 5, '#1c3a15'), blob(-3, 13, 6, '#1c3a15'),
    blob(0, 2.5, 8, '#3d7a2b'), blob(11, 0.5, 7, '#4a8a33'), blob(21.5, 1.5, 6, '#3f7d2d'), blob(30.5, 3, 4, '#4a8a33'), blob(-3, 12, 5, '#3d7a2b'),
    blob(-2, -0.5, 4.5, '#78b647'), blob(9.5, -2, 4.2, '#8cc657'), blob(20.5, -1, 3.4, '#78b647'), blob(-4, 10, 2.6, '#78b647'),
    blob(-3.2, -2.4, 1.7, '#cdee8f'), blob(8.4, -4, 1.6, '#d9f4a0'), blob(19.6, -2.6, 1.2, '#cdee8f'),
  ].join('');
}

// Dark recessed well (log body, map clip edge, bar tracks).
export function well(t, r = 8) {
  const W = 48, H = 48;
  const body = `<defs>${vgrad('wl', [[0, t.well[0]], [1, t.well[1]]])}${vgrad('sh', [[0, '#000', 0.55], [1, '#000', 0]])}</defs>
  <rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="${r}" fill="${t.outline}"/>
  <rect x="2" y="2" width="${W - 4}" height="${H - 4}" rx="${r - 1.5}" fill="url(#wl)"/>
  <rect x="2" y="2" width="${W - 4}" height="8" rx="${r - 1.5}" fill="url(#sh)"/>
  <rect x="4" y="${H - 3}" width="${W - 8}" height="1" fill="#fff" opacity="0.08"/>`;
  return { w: W, h: H, slice: [15, 16, 15, 16], svg: svg(W, H, body) };
}

// --- buttons ------------------------------------------------------------------
// 160x72, slice 30. Face gradient is flat between 40%..60% so the stretched
// centre row keeps one colour; gloss lives entirely in the top slice.
export function button(t, kind = 'secondary', { pressed = false } = {}) {
  const W = 160, H = 72;
  const c = t[kind];
  const face = pressed
    ? [[0, c[2]], [0.42, c[2]], [0.58, c[2]], [1, c[3]]]
    : [[0, c[0]], [0.42, c[1]], [0.58, c[1]], [1, c[2]]];
  const y0 = pressed ? 2 : 0;
  const body = `<defs>${vgrad('mt', [[0, t.metal[0]], [0.4, t.metal[1]], [1, t.metal[3]]])}${vgrad('fc', face)}${vgrad('gl', [[0, '#fff', pressed ? 0 : 0.42], [1, '#fff', 0]])}</defs>
  <rect x="1" y="${3 + y0}" width="${W - 2}" height="${H - 4 - y0}" rx="16" fill="${t.outline}" opacity="0.55"/>
  <rect x="1" y="${1 + y0}" width="${W - 2}" height="${H - 5 - y0}" rx="16" fill="${t.outline}"/>
  <rect x="3" y="${3 + y0}" width="${W - 6}" height="${H - 9 - y0}" rx="14" fill="url(#mt)"/>
  <rect x="7" y="${7 + y0}" width="${W - 14}" height="${H - 17 - y0}" rx="10" fill="${t.outline}" opacity="0.8"/>
  <rect x="8" y="${8 + y0}" width="${W - 16}" height="${H - 19 - y0}" rx="9" fill="url(#fc)"/>
  <rect x="11" y="${10 + y0}" width="${W - 22}" height="17" rx="8" fill="url(#gl)"/>
  <rect x="12" y="${H - 15}" width="${W - 24}" height="2" rx="1" fill="#000" opacity="${pressed ? 0 : 0.18}"/>`;
  return { w: W, h: H, slice: [30, 30, 30, 30], svg: svg(W, H, body) };
}

// --- bag slot -----------------------------------------------------------------
export function slot(t, state = 'empty') {
  const W = 96, H = 96;
  const rim = state === 'selected' ? t.gold : state === 'loss' ? ['#f2a08a', '#c05a44', '#8a3324', '#5a1d14'] : t.metal;
  const inner = state === 'loss' ? ['#2a1716', '#1e1112'] : state === 'empty' ? [t.well[0], t.well[1]] : [t.fill[0], t.well[1]];
  const body = `<defs>${vgrad('rm', [[0, rim[0]], [0.4, rim[1]], [1, rim[3]]])}${vgrad('in', [[0, inner[0]], [1, inner[1]]])}${vgrad('sh', [[0, '#000', 0.5], [1, '#000', 0]])}
  <pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="10" fill="#ff7d5c" opacity="0.10"/></pattern></defs>
  ${state === 'selected' ? `<rect x="0" y="0" width="${W}" height="${H}" rx="16" fill="${t.gold[1]}" opacity="0.35"/>` : ''}
  <rect x="2" y="2" width="${W - 4}" height="${H - 4}" rx="13" fill="${t.outline}"/>
  <rect x="4" y="4" width="${W - 8}" height="${H - 8}" rx="11" fill="url(#rm)"/>
  <rect x="${state === 'selected' ? 8 : 7}" y="${state === 'selected' ? 8 : 7}" width="${W - (state === 'selected' ? 16 : 14)}" height="${H - (state === 'selected' ? 16 : 14)}" rx="8" fill="${t.outline}"/>
  <rect x="9" y="9" width="${W - 18}" height="${H - 18}" rx="7" fill="url(#in)"/>
  ${state === 'loss' ? `<rect x="9" y="9" width="${W - 18}" height="${H - 18}" rx="7" fill="url(#hatch)"/>` : ''}
  <rect x="9" y="9" width="${W - 18}" height="10" rx="7" fill="url(#sh)"/>`;
  return { w: W, h: H, slice: [24, 24, 24, 24], svg: svg(W, H, body) };
}

// --- pill chip & bars -----------------------------------------------------------
export function chip(t, tone = 'dark') {
  const W = 56, H = 32;
  const f = tone === 'gold' ? [t.gold[1], t.gold[2]] : tone === 'red' ? ['#b84634', '#7c2619'] : tone === 'green' ? ['#3f8a3a', '#2a6227'] : [t.well[1], t.well[0]];
  const body = `<defs>${vgrad('f', [[0, f[0]], [1, f[1]]])}</defs>
  <rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="${H / 2 - 0.5}" fill="${t.outline}"/>
  <rect x="2" y="2" width="${W - 4}" height="${H - 4}" rx="${H / 2 - 2}" fill="url(#f)"/>
  <rect x="2.5" y="2.5" width="${W - 5}" height="${H - 5}" rx="${H / 2 - 2.5}" fill="none" stroke="${tone === 'dark' ? t.metal[2] : '#fff'}" stroke-opacity="${tone === 'dark' ? 0.55 : 0.3}" stroke-width="1"/>`;
  return { w: W, h: H, slice: [15, 16, 15, 16], svg: svg(W, H, body) };
}

export function barFill(colors) {
  const W = 32, H = 20;
  const body = `<defs>${vgrad('f', [[0, colors[0]], [0.5, colors[1]], [1, colors[2]]])}${vgrad('g', [[0, '#fff', 0.55], [1, '#fff', 0]])}</defs>
  <rect x="0" y="0" width="${W}" height="${H}" rx="${H / 2}" fill="url(#f)"/>
  <rect x="4" y="2" width="${W - 8}" height="6" rx="3" fill="url(#g)"/>`;
  return { w: W, h: H, slice: [9, 10, 9, 10], svg: svg(W, H, body) };
}

// Bar track: 48x24, slice 12 (min height 24).
export function track(t) {
  const W = 48, H = 24, r = 11.5;
  const body = `<defs>${vgrad("wl", [[0, t.well[0]], [1, t.well[1]]])}${vgrad("sh", [[0, "#000", 0.6], [1, "#000", 0]])}</defs>
  <rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="${r}" fill="${t.outline}"/>
  <rect x="2" y="2" width="${W - 4}" height="${H - 4}" rx="${r - 1.5}" fill="url(#wl)"/>
  <rect x="2" y="2" width="${W - 4}" height="6" rx="3" fill="url(#sh)"/>`;
  return { w: W, h: H, slice: [11, 12, 11, 12], svg: svg(W, H, body) };
}

// Title nameplate with notched ends.
export function plate(t) {
  const W = 200, H = 52;
  const body = `<defs>${vgrad('mt', [[0, t.metal[0]], [0.45, t.metal[1]], [1, t.metal[3]]])}${vgrad('fc', [[0, t.fill[0]], [1, t.well[1]]])}${rivetGrad(t)}</defs>
  <path d="M14 2 H${W - 14} L${W - 2} ${H / 2} L${W - 14} ${H - 2} H14 L2 ${H / 2} Z" fill="${t.outline}"/>
  <path d="M15 4 H${W - 15} L${W - 5} ${H / 2} L${W - 15} ${H - 4} H15 L5 ${H / 2} Z" fill="url(#mt)"/>
  <path d="M18 9 H${W - 18} L${W - 11} ${H / 2} L${W - 18} ${H - 9} H18 L11 ${H / 2} Z" fill="url(#fc)" stroke="${t.outline}" stroke-width="1.2"/>
  ${rivet(t, 20, H / 2, 3)}${rivet(t, W - 20, H / 2, 3)}`;
  return { w: W, h: H, slice: [20, 34, 20, 34], svg: svg(W, H, body) };
}

// --- map node token (fixed size, not sliced) -----------------------------------
const HEX = (cx, cy, r) => {
  const pts = [];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 3) * i;
    pts.push(`${(cx + r * Math.cos(a)).toFixed(2)},${(cy + r * Math.sin(a)).toFixed(2)}`);
  }
  return `M${pts.join(' L')} Z`;
};

export function nodeToken(t, state) {
  const S = 96, c = S / 2;
  const pal = {
    reachable: { rim: t.gold, face: ['#ffe27a', '#f0a92a'] },
    current: { rim: t.gold, face: ['#ffe27a', '#f0a92a'] },
    visited: { rim: [t.metal[1], t.metal[1], t.metal[2], t.metal[3]], face: ['#6a4a2a', '#3f2a16'] },
    unknown: { rim: ['#93a6a3', '#6f8380', '#4b5b59', '#33403e'], face: ['#34423f', '#222d2b'] },
    boss: { rim: ['#ffb39e', '#e05a3e', '#a8301f', '#681a10'], face: ['#a6301f', '#5c140c'] },
  }[state];
  const body = `<defs>${vgrad('rm', [[0, pal.rim[0]], [0.45, pal.rim[1]], [1, pal.rim[3]]])}${vgrad('fc', [[0, pal.face[0]], [1, pal.face[1]]])}${vgrad('gl', [[0, '#fff', 0.5], [1, '#fff', 0]])}</defs>
  <path d="${HEX(c, c + 3, 38)}" fill="#000" opacity="0.35"/>
  <path d="${HEX(c, c, 38)}" fill="${t.outline}"/>
  <path d="${HEX(c, c, 35)}" fill="url(#rm)"/>
  <path d="${HEX(c, c, 28)}" fill="${t.outline}" opacity="0.6"/>
  <path d="${HEX(c, c, 27)}" fill="url(#fc)"/>
  <path d="M${c - 22} ${c - 10} Q${c} ${c - 30} ${c + 22} ${c - 10} Q${c} ${c - 18} ${c - 22} ${c - 10} Z" fill="url(#gl)"/>`;
  return { w: S, h: S, svg: svg(S, S, body) };
}

// --- glyph icons (24x24 stroke drawings, outlined) ------------------------------
const GLYPHS = {
  flag: '<path d="M6 21 V3"/><path d="M6 4 L18 7.5 L6 11" fill="currentColor"/>',
  swords: '<path d="M5 19 L19 5"/><path d="M5 5 L19 19"/><path d="M3 15 L9 21"/><path d="M15 21 L21 15"/>',
  pick: '<path d="M4 21 L15.5 8.5"/><path d="M7.5 2.8 Q19 1.5 21.5 14 Q17.5 6.5 7.5 2.8 Z" fill="currentColor"/>',
  start: '<path d="M6 21 V3"/><path d="M6 4 H18 L15 7.5 L18 11 H6" fill="currentColor"/>',
  question: '<path d="M8.5 8.5 Q8.5 4.5 12 4.5 Q15.5 4.5 15.5 8 Q15.5 10.5 12 12 V14.5"/><circle cx="12" cy="19" r="0.6" fill="currentColor"/>',
  skull: '<path d="M6 13 Q5 4 12 4 Q19 4 18 13 L16 14 V18 H8 V14 Z" fill="currentColor"/><circle cx="9.5" cy="10.5" r="1.6" fill="#000" stroke="none"/><circle cx="14.5" cy="10.5" r="1.6" fill="#000" stroke="none"/>',
  hourglass: '<path d="M7 3 H17"/><path d="M7 21 H17"/><path d="M8 3 Q8 9 12 12 Q16 15 16 21"/><path d="M16 3 Q16 9 12 12 Q8 15 8 21"/>',
  portal: '<path d="M5.5 21 V10.5 Q5.5 3.5 12 3.5 Q18.5 3.5 18.5 10.5 V21 Z"/><path d="M12 9 Q15.5 12.5 12 16 Q8.5 12.5 12 9 Z" fill="currentColor"/><path d="M3.5 21 H20.5"/>',
  shield: '<path d="M12 3 L19 6 V11 Q19 17 12 21 Q5 17 5 11 V6 Z"/><path d="M9 12 L11.2 14.2 L15.5 9.5"/>',
  shieldBroken: '<path d="M12 3 L19 6 V11 Q19 17 12 21 Q5 17 5 11 V6 Z"/><path d="M12 3 L10.5 9 L13.5 12 L11 21"/>',
  trash: '<path d="M4.5 6.5 H19.5"/><path d="M9.5 6.5 V4 H14.5 V6.5"/><path d="M6.5 6.5 L7.5 20.5 H16.5 L17.5 6.5"/><path d="M10.3 10 V17"/><path d="M13.7 10 V17"/>',
  log: '<path d="M6 3 H16 L19 6 V21 H6 Z"/><path d="M9 9 H16"/><path d="M9 13 H16"/><path d="M9 17 H13"/>',
  down: '<path d="M12 4 V18"/><path d="M6 13 L12 19 L18 13"/>',
  swap: '<path d="M8 4 V20"/><path d="M4 8 L8 4 L12 8"/><path d="M16 20 V4"/><path d="M12 16 L16 20 L20 16"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7 V12 L15.5 14"/>',
  leaf: '<path d="M5 19 Q5 5 19 5 Q19 19 5 19 Z"/><path d="M5 19 L13.5 10.5"/>',
  snow: '<path d="M12 3 V21"/><path d="M4.2 7.5 L19.8 16.5"/><path d="M4.2 16.5 L19.8 7.5"/><path d="M9.5 4.5 L12 7 L14.5 4.5"/><path d="M9.5 19.5 L12 17 L14.5 19.5"/>',
  bag: '<path d="M5 9 Q5 6.5 7.5 6.5 H16.5 Q19 6.5 19 9 V19 Q19 21 17 21 H7 Q5 21 5 19 Z"/><path d="M9 6.5 V5 Q9 3 12 3 Q15 3 15 5 V6.5"/><path d="M5 12.5 H19"/>',
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11 V16.5"/><circle cx="12" cy="7.8" r="0.5" fill="currentColor"/>',
  pin: '<path d="M12 21 Q5 13.5 5 9.5 Q5 3.5 12 3.5 Q19 3.5 19 9.5 Q19 13.5 12 21 Z"/><circle cx="12" cy="9.5" r="2.5"/>',
};

export function glyph(name, { color = '#f6eed6', outline = '#0a1213', size = 24, weight = 2.4 } = {}) {
  const g = GLYPHS[name];
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke-linecap="round" stroke-linejoin="round">
  <g stroke="${outline}" stroke-width="${weight + 2.6}" color="${outline}">${g}</g>
  <g stroke="${color}" stroke-width="${weight}" color="${color}">${g}</g></svg>`;
}

export const dataUri = (s) => `data:image/svg+xml;base64,${Buffer.from(s).toString('base64')}`;
