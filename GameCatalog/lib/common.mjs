// Shared helpers for the GameCatalog builders: live CSV loading, Korean locale lookup,
// build warnings, and the local MSW thumbnail cache.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

export const catalogDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const root = path.resolve(catalogDir, '..');
// GAMECATALOG_DATA_DIR lets tests point the builder at a copied Catalogs folder.
export const dataDir = process.env.GAMECATALOG_DATA_DIR ? path.resolve(process.env.GAMECATALOG_DATA_DIR) : path.join(root, 'RootDesk/MyDesk/Data/Catalogs');
export const cacheDir = path.join(catalogDir, 'cache');

export const readText = file => fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');

// RFC4180-style parser: quoted cells may hold commas, quotes ("") and line breaks.
export function parseCsv(text, source) {
  const rows = [];
  let row = [], cell = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"') {
      if (quoted && text[i + 1] === '"') { cell += '"'; i++; } else quoted = !quoted;
    } else if (c === ',' && !quoted) { row.push(cell); cell = ''; }
    else if (c === '\n' && !quoted) { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; }
    else cell += c;
  }
  if (quoted) throw Error(`${source}: unclosed CSV quote`);
  if (cell || row.length) { row.push(cell.replace(/\r$/, '')); rows.push(row); }
  const headers = rows.shift() || [];
  return rows.filter(r => r.some(Boolean)).map((r, index) => {
    if (r.length !== headers.length) throw Error(`${source}: row ${index + 2} has ${r.length} cells, expected ${headers.length}`);
    return Object.fromEntries(headers.map((h, i) => [h, r[i]]));
  });
}

const csvCache = new Map();
export function load(name) {
  if (!csvCache.has(name)) csvCache.set(name, parseCsv(readText(path.join(dataDir, name)), name));
  return csvCache.get(name);
}
export function tryLoad(name, warn) {
  try { return load(name); } catch (error) { warn(`${name} 읽기 실패: ${error.message}`); return []; }
}

// Every Locale*Data.csv shares Key/ko columns; the key prefix decides the file, so a merged map is lossless.
let localeMap;
export function locale() {
  if (!localeMap) {
    localeMap = {};
    for (const file of fs.readdirSync(dataDir).filter(f => /^Locale.*Data\.csv$/.test(f))) {
      for (const row of load(file)) if (row.ko) localeMap[row.Key] = row.ko;
    }
  }
  return localeMap;
}
export const t = (key, fallback) => locale()[key] ?? fallback ?? key;

export function json(text, fallback, warn, label) {
  if (text === undefined || text === null || String(text).trim() === '') return fallback;
  try { return JSON.parse(text); } catch (error) { warn?.(`${label}: JSON 해석 실패 (${error.message})`); return fallback; }
}

export const num = v => (v === undefined || v === null || v === '' || Number.isNaN(Number(v)) ? null : Number(v));
export const pct = (v, digits = 2) => `${Math.round(Number(v) * 10 ** (digits + 2)) / 10 ** digits}%`;
export const bpPct = bp => `${Math.round(Number(bp)) / 100}%`;
export const signed = v => (Number(v) > 0 ? '+' : '') + v;

export const labels = {
  grade: {COMMON: '일반', RARE: '희귀', EPIC: '영웅', LEGENDARY: '전설', ULTIMATE: '궁극'},
  gradeOrder: ['COMMON', 'RARE', 'EPIC', 'LEGENDARY', 'ULTIMATE'],
  dungeonGrade: {LOWER: '하급', INTERMEDIATE: '중급', UPPER: '상급', HIGHEST: '최상급'},
  gradeByOrder: {1: '하급', 2: '중급', 3: '상급', 4: '최상급'},
  expColumnByOrder: {1: 'experienceLOW', 2: 'experienceMID', 3: 'experienceHIGH', 4: 'experienceTOP'},
  theme: {COMMON: '공통', FOREST: '숲', LAVA: '화산', SNOW: '설원', RUINS: '유적', CANYON: '협곡'},
  element: {FIRE: '화염', ICE: '얼음', WIND: '바람', EARTH: '땅', fire: '화염', ice: '얼음', wind: '바람', earth: '땅',
    electric: '전격', poison: '독', none: '무속성', '': '무속성'},
  stat: {sense: '감각', str: '힘', int: '지능', vit: '체력', agi: '민첩', luck: '행운'},
  slot: {WEAPON: '무기', ARMOR: '방어구', ACCESSORY: '장신구'},
  damageType: {physical: '물리', magic: '마법', PHYSICAL: '물리', MAGIC: '마법'},
  monsterKind: {NORMAL: '일반', ELITE: '정예', BOSS: '보스'},
  role: {NORMAL: '일반', ELITE: '정예', BOSS: '보스', HIDDEN_BOSS: '히든 보스', DIMENSIONAL_BOSS: '차원 보스',
    INVADER_NORMAL: '차원 침략자', INVADER_ELITE: '차원 침략 정예'},
  skillKind: {ACTIVE: '액티브', PASSIVE: '패시브', MIXED: '혼합'},
  status: {STUN: '기절', SLOW: '둔화', WEAKEN: '약화', MANA_SEAL: '마나 봉인', POISON: '중독', BURN: '화상', FREEZE: '빙결',
    CURSE: '저주', BLEED: '출혈', SHOCK: '감전'},
  selector: {SELF: '자신', NEAREST_ENEMY: '가장 가까운 적', LOWEST_HP_ALLY: 'HP가 가장 낮은 아군', ALL_ENEMIES: '모든 적',
    ALL_ALLIES: '모든 아군', RANDOM_ENEMY: '무작위 적', FARTHEST_ENEMY: '가장 먼 적', HIGHEST_ATTACK_ENEMY: '공격력이 가장 높은 적'},
};

// ---- MSW thumbnail cache -------------------------------------------------------------
// Icons live on the public MSW resource-search CDN keyed by RUID. They are downloaded once
// into cache/ so the HTML opens offline afterwards; failures fall back to the CDN URL.
const CDN = 'https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/';
const wanted = new Map(); // ruid -> preferred extensions
export function image(ruidIn, prefer = ['png']) {
  const ruid = String(ruidIn || '').replace(/^thumbnail:\/\//, '').trim().toLowerCase();
  if (!/^[0-9a-f]{32}$/.test(ruid)) return '';
  if (!wanted.has(ruid)) wanted.set(ruid, prefer);
  return `@img:${ruid}`; // resolved into a real path by resolveImages()
}

export async function resolveImages(payload, {offline = false, log = console.log} = {}) {
  fs.mkdirSync(cacheDir, {recursive: true});
  const missFile = path.join(cacheDir, 'missing.json');
  const known = json(fs.existsSync(missFile) ? readText(missFile) : '', {});
  const now = Date.now(), retryMs = 7 * 24 * 3600 * 1000;
  const cached = ruid => wanted.get(ruid).map(ext => `${ruid}.${ext}`).find(f => fs.existsSync(path.join(cacheDir, f)));
  // Reuse icons already verified by the skill-icon review before touching the network.
  const seed = path.join(root, 'output/skill-icon-review/images');
  for (const ruid of wanted.keys()) {
    const src = path.join(seed, ruid + '.png');
    if (!cached(ruid) && fs.existsSync(src)) fs.copyFileSync(src, path.join(cacheDir, ruid + '.png'));
  }
  // Sprites imported into Maker (RootDesk/**/*.sprite) are private uploads that the public
  // resource-search CDN does not serve; their UGC thumbnail needs the recorded resource_version.
  const ugc = privateSpriteThumbnails();
  const todo = [...wanted.keys()].filter(r => !cached(r) && !(known[r] && !ugc.has(r) && now - known[r] < retryMs));
  let downloaded = 0, failed = 0, network = !offline;
  if (todo.length && network) {
    try { await fetchWithTimeout(CDN + todo[0] + '.' + wanted.get(todo[0])[0], 6000, 'HEAD'); }
    catch { network = false; log(`  이미지 서버에 연결할 수 없어 새 아이콘 ${todo.length}개는 온라인 주소로 연결합니다.`); }
  }
  if (todo.length && network) {
    log(`  새 아이콘 ${todo.length}개 내려받는 중…`);
    let cursor = 0;
    await Promise.all(Array.from({length: 12}, async () => {
      while (cursor < todo.length) {
        const ruid = todo[cursor++];
        let ok = false;
        const sources = wanted.get(ruid).map(ext => [CDN + ruid + '.' + ext, ext]);
        if (ugc.has(ruid)) sources.push([ugc.get(ruid), 'png']);
        for (const [url, ext] of sources) {
          try {
            const res = await fetchWithTimeout(url, 15000);
            if (!res.ok) continue;
            const body = Buffer.from(await res.arrayBuffer());
            if (body.length < 32) continue;
            fs.writeFileSync(path.join(cacheDir, `${ruid}.${ext}`), body);
            ok = true; break;
          } catch { /* try next source */ }
        }
        if (ok) { downloaded++; delete known[ruid]; } else { failed++; known[ruid] = now; }
      }
    }));
    fs.writeFileSync(missFile, JSON.stringify(known, null, 1));
  }
  const map = {}, missing = [];
  for (const ruid of wanted.keys()) {
    const file = cached(ruid);
    // Known-missing RUIDs (e.g. private uploads not on the public CDN) render as an empty slot.
    if (!file && known[ruid]) missing.push(ruid);
    map[ruid] = file ? `cache/${file}` : known[ruid] ? '' : CDN + ruid + '.' + wanted.get(ruid).at(-1);
  }
  const text = JSON.stringify(payload).replace(/"@img:([0-9a-f]{32})"/g, (_, r) => JSON.stringify(map[r]));
  return {payload: JSON.parse(text), missing, stats: {total: wanted.size, downloaded, failed,
    local: Object.values(map).filter(v => v.startsWith('cache/')).length}};
}

function privateSpriteThumbnails() {
  const out = new Map();
  const walk = dir => {
    for (const entry of fs.readdirSync(dir, {withFileTypes: true})) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.endsWith('.sprite')) {
        const meta = json(readText(full), null)?.ContentProto?.Json;
        const ruid = String(meta?.resource_guid || '').toLowerCase(), version = meta?.resource_version;
        if (/^[0-9a-f]{32}$/.test(ruid) && version) {
          out.set(ruid, `https://mod-ugc-thumbnail.dn.nexoncdn.co.kr/${ruid.slice(0, 2)}/${ruid.slice(2, 4)}/${ruid}/${version}/${ruid}_64.png`);
        }
      }
    }
  };
  try { walk(path.join(root, 'RootDesk')); } catch { /* optional source */ }
  return out;
}

async function fetchWithTimeout(url, ms, method = 'GET') {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    const res = await fetch(url, {method, signal: ctrl.signal});
    if (method === 'HEAD' && res.status >= 500) throw Error('server ' + res.status);
    return res;
  } finally { clearTimeout(timer); }
}
