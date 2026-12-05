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
// Sounds share the cache and freshness checks: the same CDN serves <ruid>.ogg for bgm/effect resources.
export const soundRuids = new Set();
export function sound(ruidIn) {
  const src = image(ruidIn, ['ogg']);
  if (src) soundRuids.add(src.slice(5));
  return src;
}

// Returns image paths for every wanted RUID plus, per RUID, whether it could be loaded.
// cache/meta.json remembers where each cached file came from (URL + ETag/size). Every online
// build re-validates cached files with HEAD requests, so a re-upload under the same RUID (new
// ETag, or a new resource_version in a Maker .sprite) replaces the stale local copy.
export async function resolveImages(payload, {offline = false, log = console.log} = {}) {
  fs.mkdirSync(cacheDir, {recursive: true});
  const missFile = path.join(cacheDir, 'missing.json'), metaFile = path.join(cacheDir, 'meta.json');
  const known = json(fs.existsSync(missFile) ? readText(missFile) : '', {});
  const meta = json(fs.existsSync(metaFile) ? readText(metaFile) : '', {});
  const now = Date.now();
  const cached = ruid => wanted.get(ruid).map(ext => `${ruid}.${ext}`).find(f => fs.existsSync(path.join(cacheDir, f)));
  const ugc = privateSpriteThumbnails();
  // Group uploads are not indexed by the public search CDN. Use their exact uploaded originals.
  const generated = new Set();
  const stoneManifest = path.join(root, 'Assets/UI/SkillStones/manifest.json');
  if (fs.existsSync(stoneManifest)) {
    for (const entry of JSON.parse(readText(stoneManifest)).grades || []) {
      if (!wanted.has(entry.ruid)) continue;
      const source = path.join(path.dirname(stoneManifest), entry.file);
      const destination = path.join(cacheDir, entry.ruid + '.png');
      if (!fs.existsSync(source)) continue;
      const bytes = fs.readFileSync(source);
      if (!fs.existsSync(destination) || !bytes.equals(fs.readFileSync(destination))) fs.copyFileSync(source, destination);
      generated.add(entry.ruid);
      delete known[entry.ruid];
    }
  }
  // Manual exploration terrain (dungeon map tab): group uploads whose originals sit next to this local manifest.
  const terrainManifest = path.join(root, 'SourceAssets/MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/manifest.json');
  if (fs.existsSync(terrainManifest)) {
    for (const entry of JSON.parse(readText(terrainManifest)).samples || []) {
      const ruid = String(entry.ruid || '').toLowerCase();
      if (!wanted.has(ruid) || !entry.file) continue;
      const source = path.resolve(path.dirname(terrainManifest), entry.file);
      const destination = path.join(cacheDir, ruid + '.png');
      if (!fs.existsSync(source)) continue;
      if (!fs.existsSync(destination) || fs.statSync(destination).size !== fs.statSync(source).size) fs.copyFileSync(source, destination);
      generated.add(ruid);
      delete known[ruid];
    }
  }
  for (const itemManifest of ['Assets/UI/ItemIcons/manifest.json', 'Assets/UI/StatusIcons/manifest.json', 'Assets/UI/SkillIcons/manifest.json', 'SourceAssets/UI/Shop/DimensionCrystal/manifest.json'].map(p => path.join(root, p))) {
    if (!fs.existsSync(itemManifest)) continue;
    const manifest = JSON.parse(readText(itemManifest));
    const entries = manifest.items || (manifest.ruid && manifest.source ? [{...manifest, path: manifest.source}] : []);
    for (const entry of entries) {
      if (entry.status !== 'uploaded' || !wanted.has(entry.ruid) || !entry.path) continue;
      const source = path.resolve(root, entry.path);
      if (!source.startsWith(root + path.sep) || !fs.existsSync(source)) continue;
      const destination = path.join(cacheDir, entry.ruid + '.png');
      const bytes = fs.readFileSync(source);
      if (!fs.existsSync(destination) || !bytes.equals(fs.readFileSync(destination))) fs.copyFileSync(source, destination);
      generated.add(entry.ruid);
      delete known[entry.ruid];
    }
  }
  const sourcesOf = ruid => {
    const list = wanted.get(ruid).map(ext => [CDN + ruid + '.' + ext, ext]);
    if (ugc.has(ruid)) list.unshift([ugc.get(ruid), 'png']); // versioned URL: new version = new file
    return list;
  };
  // Reuse icons already verified by the skill-icon review before touching the network.
  const seed = path.join(root, 'output/skill-icon-review/images');
  for (const ruid of wanted.keys()) {
    const src = path.join(seed, ruid + '.png');
    if (!cached(ruid) && fs.existsSync(src)) fs.copyFileSync(src, path.join(cacheDir, ruid + '.png'));
  }
  let network = !offline, downloaded = 0, failed = 0, refreshed = 0, revalidated = 0;
  if (network) {
    try { await fetchWithTimeout(CDN, 6000, 'HEAD'); } catch { network = false; }
    if (!network) log('  이미지 서버에 연결할 수 없어 캐시된 아이콘으로 표시합니다 (최신 여부 재확인 생략).');
  }
  const download = async ruid => {
    for (const [url, ext] of sourcesOf(ruid)) {
      try {
        const res = await fetchWithTimeout(url, 15000);
        if (!res.ok) continue;
        const body = Buffer.from(await res.arrayBuffer());
        if (body.length < 32) continue;
        for (const e of wanted.get(ruid).concat('png')) { const p = path.join(cacheDir, `${ruid}.${e}`); if (e !== ext && fs.existsSync(p)) fs.rmSync(p); }
        fs.writeFileSync(path.join(cacheDir, `${ruid}.${ext}`), body);
        meta[ruid] = {url, etag: res.headers.get('etag') || '', size: body.length, checkedAt: now};
        delete known[ruid];
        return true;
      } catch { /* try next source */ }
    }
    return false;
  };
  const pool = async (items, fn) => {
    let cursor = 0;
    await Promise.all(Array.from({length: 16}, async () => { while (cursor < items.length) await fn(items[cursor++]); }));
  };
  if (network) {
    // Every online build retries anything not cached, so a fresh upload shows up at once. missing.json only
    // records the last failure so offline builds can still flag those RUIDs instead of pointing at the CDN.
    const todo = [...wanted.keys()].filter(r => !cached(r));
    if (todo.length) log(`  캐시에 없는 아이콘·사운드 ${todo.length}개 내려받는 중…`);
    await pool(todo, async ruid => { if (await download(ruid)) downloaded++; else { failed++; known[ruid] = now; } });
    // Freshness: same RUID but different source/ETag/size means the resource was replaced.
    const check = [...wanted.keys()].filter(r => cached(r) && !todo.includes(r) && !generated.has(r));
    await pool(check, async ruid => {
      const [url] = sourcesOf(ruid)[0];
      const m = meta[ruid];
      if (m && m.url !== url && ugc.has(ruid)) { if (await download(ruid)) refreshed++; return; }
      try {
        const res = await fetchWithTimeout(m?.url || url, 8000, 'HEAD');
        if (!res.ok) return;
        const etag = res.headers.get('etag') || '', size = Number(res.headers.get('content-length') || 0);
        const fileSize = fs.statSync(path.join(cacheDir, cached(ruid))).size;
        const changed = m ? (etag && m.etag && etag !== m.etag) || (size && size !== m.size) : (size && size !== fileSize);
        if (changed) { if (await download(ruid)) refreshed++; }
        else meta[ruid] = {url: m?.url || url, etag, size: size || fileSize, checkedAt: now};
        revalidated++;
      } catch { /* keep the cached copy */ }
    });
    fs.writeFileSync(missFile, JSON.stringify(known, null, 1));
    fs.writeFileSync(metaFile, JSON.stringify(meta, null, 1));
  }
  const map = {}, missing = [];
  for (const ruid of wanted.keys()) {
    const file = cached(ruid);
    if (!file && known[ruid]) missing.push(ruid);
    map[ruid] = file ? `cache/${file}` : known[ruid] ? '' : CDN + ruid + '.' + wanted.get(ruid).at(-1);
  }
  const text = JSON.stringify(payload).replace(/"@img:([0-9a-f]{32})"/g, (_, r) => JSON.stringify(map[r]));
  return {payload: JSON.parse(text), missing, stats: {total: wanted.size, downloaded, failed, refreshed, revalidated,
    local: Object.values(map).filter(v => v.startsWith('cache/')).length, offline: !network}};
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
