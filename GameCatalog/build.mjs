// GameCatalog builder: reads the live game CSVs, writes index.html (+ events.html for the
// Events tab) and optionally opens it. Run through ../GameCatalog.cmd or:
//   node GameCatalog/build.mjs [--open] [--offline]
import fs from 'node:fs';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {catalogDir, cacheDir, readText, resolveImages, soundRuids} from './lib/common.mjs';
import {buildEvents} from './lib/events.mjs';
import {buildSkills, buildEquipment, buildDungeons} from './lib/catalog.mjs';
import {buildDungeonMaps} from './lib/dungeon-maps.mjs';
import {buildShop, buildObjectives, buildCompetitive} from './lib/liveops.mjs';
import {buildItems} from './lib/items.mjs';
import {buildSounds, attachSoundMeta} from './lib/sounds.mjs';
import {buildBgmCandidates} from './lib/bgm-candidates.mjs';

const args = new Set(process.argv.slice(2));
const warnings = [];
const warn = message => { if (!warnings.includes(message)) warnings.push(message); };
const errors = {};
const guard = (tab, fn, fallback) => {
  try { return fn(); } catch (error) { errors[tab] = error.stack || String(error); console.error(`[${tab}] 생성 실패: ${error.message}`); return fallback; }
};

console.log('게임 데이터 읽는 중…');
const events = guard('events', () => buildEvents(warn), null);
const skills = guard('skills', () => buildSkills(warn), {skills: [], counts: {}});
const equipment = guard('equipment', () => buildEquipment(warn), {items: []});
const dungeons = guard('dungeons', () => buildDungeons(warn, skills), {dungeons: [], monsters: {}, reserve: []});
const dungeonMaps = guard('dungeon-maps', () => buildDungeonMaps(warn), {maps: [], graphs: {}, tileSize: 1384, viewport: {w: 1384, h: 744}, roleLabels: {}});
const shop = guard('shop', () => buildShop(warn, skills), {tabs: [], products: []});
const competitive = guard('competitive', () => buildCompetitive(warn, skills, dungeons), {champions: {tracks: [], schedule: [], progression: []}, alliance: {examples: [], scoringGroups: [], objectives: [], identities: [], missions: [], route: []}, league: {tiers: [], points: [], season: [], tickets: [], score: [], chestCount: 0, chestRewards: [], seasonRewards: [], rivalPolicy: ''}});
const objectives = guard('objectives', () => buildObjectives(warn, skills), {missions: [], milestones: [], otherQuests: [], achievementGroups: [], missingCopy: []});
const items = guard('items', () => buildItems(warn, skills), {items: [], groups: []});
const soundsEmpty = {catalogOk: false, cuesOk: false, states: [], keepScreens: [], mapBgm: [], cues: [], excluded: [], widgets: [], assetSounds: [], problems: [], meta: {}};
let sounds = guard('sounds', () => buildSounds(warn), soundsEmpty);
const bgmCandidates = guard('bgm-candidates', () => buildBgmCandidates(), {groups: [], tracks: [], uniqueCount: 0});

const generatedAt = new Date().toISOString();
sounds = await attachSoundMeta(sounds, [...soundRuids], {offline: args.has('--offline'), cacheFile: path.join(cacheDir, 'sound-meta.json')}).catch(() => sounds);
const {payload: resolved, stats, missing} = await resolveImages({skills, equipment, dungeons, dungeonMaps, shop, objectives, competitive, items, sounds, bgmCandidates, events}, {offline: args.has('--offline')});
for (const ruid of missing) warn(soundRuids.has(ruid) ? `사운드: 공개 리소스 서버에서 받을 수 없는 RUID ${ruid} (재생 불가로 표시)` : `이미지: 공개 리소스 서버에서 찾을 수 없는 RUID ${ruid} (빈 칸으로 표시)`);
const {events: eventsResolved, ...payload} = resolved;

// Every icon carries its in-game link (lib/catalog.mjs). A linked RUID whose image could not be
// fetched from any source is also a problem; count problem entities per tab for the ⚠ badges.
const missingSet = new Set(missing);
const linkNodes = [];
const walk = (node, tab) => {
  if (Array.isArray(node)) { for (const x of node) walk(x, tab); return; }
  if (!node || typeof node !== 'object') return;
  if (node.link && typeof node.link === 'object' && 'status' in node.link) linkNodes.push([tab, node]);
  for (const [k, v] of Object.entries(node)) if (k !== 'link') walk(v, tab);
};
walk(payload.skills, 'skills'); walk(payload.equipment, 'equipment'); walk(payload.dungeons, 'dungeons'); walk(payload.dungeonMaps, 'dungeonMaps'); walk(payload.shop, 'shop');
walk(payload.items, 'items'); walk(payload.sounds, 'sounds');
const linkProblems = {skills: new Set(), equipment: new Set(), dungeons: new Set(), dungeonMaps: new Set(), shop: new Set(), items: new Set(), sounds: new Set()};
for (const [tab, node] of linkNodes) {
  if (node.link.status === 'linked' && missingSet.has(node.link.ruid)) node.link = {...node.link, status: 'unloaded', label: tab === 'sounds' ? '사운드 파일을 받을 수 없음' : '이미지를 불러올 수 없음'};
  if (node.link.status !== 'linked' && node.enabled !== false) linkProblems[tab].add(node.id || node.key || `${node.name}|${node.link.via}`);
}
// Shop / missions / achievements / items: a visible (enabled) row with any problem counts once.
for (const p of payload.shop.products) if (p.enabled && p.problems.length) linkProblems.shop.add(p.id);
for (const i of payload.items.items) if (i.enabled && i.problems.length) linkProblems.items.add(i.id);
for (const p of payload.sounds.problems) linkProblems.sounds.add(p);
const rowProblems = rows => rows.filter(o => o.enabled && o.problems.length).length;
const O = payload.objectives;
const liveCounts = {daily: rowProblems([...O.missions, ...O.milestones, ...O.otherQuests]),
  achievements: rowProblems(O.achievementGroups.flatMap(g => g.items)),
  competitive: warnings.filter(w => /^(챔피언스|연합전|리그)/.test(w)).length};
const data = {generatedAt, warnings, errors, eventCount: events?.eventCount ?? 0, eventLinkProblems: events?.counts?.linkProblems ?? 0,
  linkProblems: {...Object.fromEntries(Object.entries(linkProblems).map(([k, v]) => [k, v.size])), ...liveCounts}, ...payload};

const embed = (template, marker, value) => {
  if (!template.includes(marker)) throw Error(`템플릿에 ${marker} 자리표시자가 없습니다.`);
  return template.replace(marker, () => JSON.stringify(value).replaceAll('<', '\\u003c'));
};
fs.writeFileSync(path.join(catalogDir, 'index.html'), embed(readText(path.join(catalogDir, 'templates/index.template.html')), '__CATALOG_DATA__', data));
if (eventsResolved) fs.writeFileSync(path.join(catalogDir, 'events.html'), embed(readText(path.join(catalogDir, 'templates/events.template.html')), '__EVENT_DATA__', {...eventsResolved, warnings: warnings.filter(w => w.startsWith('이벤트'))}));
else fs.writeFileSync(path.join(catalogDir, 'events.html'), `<!doctype html><meta charset="utf-8"><body style="background:#101415;color:#eee;font-family:sans-serif;padding:30px"><h2>이벤트 데이터 생성 실패</h2><pre>${String(errors.events).replace(/</g, '&lt;')}</pre>`);

console.log(JSON.stringify({
  events: events?.eventCount ?? 0, skills: skills.skills.length, equipment: equipment.items.length,
  dungeons: dungeons.dungeons.length, dungeonMaps: dungeonMaps.maps.length, shopProducts: shop.products.length, items: items.items.length,
  bgmCandidates: {entries: bgmCandidates.tracks.length, uniqueTracks: bgmCandidates.uniqueCount},
  sounds: {bgmTracks: sounds.states.reduce((s, x) => s + x.tracks.length, 0), mapBgm: sounds.mapBgm.length, uiCues: sounds.cues.length, widgetSounds: sounds.widgets.length}, missions: objectives.missions.length, achievements: objectives.achievementGroups.reduce((s, g) => s + g.items.length, 0), monsters: Object.keys(dungeons.monsters).length, reserveMonsters: dungeons.reserve.length,
  images: stats, linkProblems: data.linkProblems, warnings: warnings.length, failedTabs: Object.keys(errors),
}, null, 2));
if (warnings.length) console.log('데이터 경고:\n  - ' + warnings.slice(0, 30).join('\n  - ') + (warnings.length > 30 ? `\n  … 외 ${warnings.length - 30}건 (HTML 상단에서 전체 확인)` : ''));

if (args.has('--open')) {
  const file = path.join(catalogDir, 'index.html');
  const [cmd, cmdArgs] = process.platform === 'win32' ? ['cmd', ['/c', 'start', '""', `"${file}"`]]
    : process.platform === 'darwin' ? ['open', [file]] : ['xdg-open', [file]];
  spawn(cmd, cmdArgs, {detached: true, stdio: 'ignore', windowsVerbatimArguments: process.platform === 'win32'}).unref();
}
process.exitCode = Object.keys(errors).length ? 1 : 0;
