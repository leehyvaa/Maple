// GameCatalog builder: reads the live game CSVs, writes index.html (+ events.html for the
// Events tab) and optionally opens it. Run through ../GameCatalog.cmd or:
//   node GameCatalog/build.mjs [--open] [--offline]
import fs from 'node:fs';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {catalogDir, readText, resolveImages} from './lib/common.mjs';
import {buildEvents} from './lib/events.mjs';
import {buildSkills, buildEquipment, buildDungeons} from './lib/catalog.mjs';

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

const generatedAt = new Date().toISOString();
const {payload, stats, missing} = await resolveImages({skills, equipment, dungeons}, {offline: args.has('--offline')});
for (const ruid of missing) warn(`이미지: 공개 리소스 서버에서 찾을 수 없는 RUID ${ruid} (빈 칸으로 표시)`);
const data = {generatedAt, warnings, errors, eventCount: events?.eventCount ?? 0, ...payload};

const embed = (template, marker, value) => {
  if (!template.includes(marker)) throw Error(`템플릿에 ${marker} 자리표시자가 없습니다.`);
  return template.replace(marker, () => JSON.stringify(value).replaceAll('<', '\\u003c'));
};
fs.writeFileSync(path.join(catalogDir, 'index.html'), embed(readText(path.join(catalogDir, 'templates/index.template.html')), '__CATALOG_DATA__', data));
if (events) fs.writeFileSync(path.join(catalogDir, 'events.html'), embed(readText(path.join(catalogDir, 'templates/events.template.html')), '__EVENT_DATA__', events));
else fs.writeFileSync(path.join(catalogDir, 'events.html'), `<!doctype html><meta charset="utf-8"><body style="background:#101415;color:#eee;font-family:sans-serif;padding:30px"><h2>이벤트 데이터 생성 실패</h2><pre>${String(errors.events).replace(/</g, '&lt;')}</pre>`);

console.log(JSON.stringify({
  events: events?.eventCount ?? 0, skills: skills.skills.length, equipment: equipment.items.length,
  dungeons: dungeons.dungeons.length, monsters: Object.keys(dungeons.monsters).length, reserveMonsters: dungeons.reserve.length,
  images: stats, warnings: warnings.length, failedTabs: Object.keys(errors),
}, null, 2));
if (warnings.length) console.log('데이터 경고:\n  - ' + warnings.slice(0, 30).join('\n  - ') + (warnings.length > 30 ? `\n  … 외 ${warnings.length - 30}건 (HTML 상단에서 전체 확인)` : ''));

if (args.has('--open')) {
  const file = path.join(catalogDir, 'index.html');
  const [cmd, cmdArgs] = process.platform === 'win32' ? ['cmd', ['/c', 'start', '""', `"${file}"`]]
    : process.platform === 'darwin' ? ['open', [file]] : ['xdg-open', [file]];
  spawn(cmd, cmdArgs, {detached: true, stdio: 'ignore', windowsVerbatimArguments: process.platform === 'win32'}).unref();
}
process.exitCode = Object.keys(errors).length ? 1 : 0;
