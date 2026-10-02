// Sound tab: background music and UI sound effects wired into the game, playable from the HTML.
//   BGM      BGMTrackData via UIPresentationFeatureCatalogLogic.BuildBGMTracks + BGMStateLogic route maps,
//            plus map-level SoundComponent BGM (map/*.map)
//   UI SFX   AudioCueData via AutoBattlerAdoptionCatalogLogic.BuildAudioCues, the _AudioCueLogic:Play call
//            sites, UIMotionPresetData.audioCueKey and the widget-kit click RUIDs
// Monster attack / hit / death cues are left out on purpose: their RUIDs come from each monster's own resource.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {tryLoad, readText, root, json, sound} from './common.mjs';
import {linkOf} from './catalog.mjs';

const STATE_LABEL = {HOME: '홈', MANAGEMENT: '관리', EXPLORATION: '탐험', COMBAT: '전투', RESULT: '결과 · 정산', SOCIAL: '소셜', DIALOG: '대화', SHOP: '상점'};
const REQUIRED_STATES = ['HOME', 'MANAGEMENT', 'EXPLORATION', 'COMBAT', 'RESULT', 'SOCIAL', 'DIALOG', 'SHOP'];
const EXCLUDED_CUE = /^COMBAT_MONSTER_/; // monster-owned SFX (ExpeditionReplayCueSupportLogic.PlayMonsterSfx)
const code = rel => { try { return readText(path.join(root, rel)); } catch { return ''; } };

function walk(dir, ext, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, {withFileTypes: true})) {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) walk(full, ext, out); else if (e.name.endsWith(ext)) out.push(full);
  }
  return out;
}
const rel = file => path.relative(root, file).replaceAll('\\', '/');

// Nearest enclosing `method` / `handler` above a line, for "where does this play" labels.
function ownerAt(lines, index) {
  for (let i = index; i >= 0; i--) {
    const m = lines[i].match(/^\s*(?:method\s+\S+\s+(\w+)\(|handler\s+(\w+)\()/);
    if (m) return m[1] || m[2];
  }
  return '';
}

// BGMStateLogic.BuildRouteStateMaps: KEY = "STATE" pairs inside each table literal.
function routeMaps(warn) {
  const src = code('RootDesk/MyDesk/Shared/Presentation/BGMStateLogic.mlua');
  const table = name => {
    const body = (src.match(new RegExp(`self\\.${name}\\s*=\\s*\\{([\\s\\S]*?)\\}`)) || [])[1] || '';
    return [...body.matchAll(/(\w+)\s*=\s*"(\w+)"/g)].map(m => [m[1], m[2]]);
  };
  const byAction = table('StateByAction'), byScreen = table('StateByScreen');
  const keep = [...((src.match(/method string ResolveState[\s\S]*?\n\t\tif ([^\n]*?) then return self\.CurrentState end/) || [])[1] || '').matchAll(/screen == "(\w+)"/g)].map(m => m[1]);
  if (!byScreen.length) warn('사운드: BGMStateLogic의 화면→음악 상태 표를 읽지 못했습니다 — 카탈로그 규칙을 코드와 다시 맞춰야 합니다');
  return {byAction, byScreen, keep};
}

export function buildSounds(warn) {
  const problems = []; // tab-level banner lines
  const bad = msg => { warn('사운드: ' + msg); problems.push(msg); };

  // ---- BGM tracks, validated exactly like BuildBGMTracks (one bad row rejects the whole catalog).
  const trackRows = tryLoad('BGMTrackData.csv', warn);
  const seen = new Set();
  let catalogOk = trackRows.length > 0;
  const tracks = trackRows.map(r => {
    const rowProblems = [];
    const stateKey = String(r.stateKey || '').toUpperCase();
    const weight = Math.floor(Number(r.weight) || 0), volume = Number(r.volume) || 0;
    if (!r.trackId) rowProblems.push('trackId 없음');
    if (!stateKey) rowProblems.push('stateKey 없음');
    if (seen.has(r.trackId)) rowProblems.push('trackId 중복');
    if (String(r.ruid || '').length !== 32) rowProblems.push('RUID가 32자가 아님');
    if (weight < 1) rowProblems.push('weight < 1');
    if (volume <= 0 || volume > 1) rowProblems.push('volume이 0 초과 1 이하가 아님');
    seen.add(r.trackId);
    if (rowProblems.length) { catalogOk = false; bad(`BGMTrackData ${r.trackId || '(빈 ID)'}: ${rowProblems.join(', ')} — 게임이 BGM 카탈로그 전체를 거부해 배경음악이 나오지 않습니다`); }
    return {id: r.trackId, state: stateKey, ruid: r.ruid, weight, volume, enabled: r.enabled === 'true', source: r.sourceReference,
      audio: sound(r.ruid), link: linkOf(r.ruid, 'BGMTrackData.ruid'), problems: rowProblems};
  });
  const {byAction, byScreen, keep} = routeMaps(warn);
  const states = REQUIRED_STATES.concat([...new Set(tracks.map(t => t.state))].filter(s => !REQUIRED_STATES.includes(s))).map(key => {
    const list = tracks.filter(t => t.state === key);
    const live = list.filter(t => t.enabled);
    const total = live.reduce((s, t) => s + t.weight, 0);
    for (const t of list) t.share = t.enabled && total ? `${Math.round(1000 * t.weight / total) / 10}%` : '';
    if (REQUIRED_STATES.includes(key) && !live.length) { catalogOk = false; bad(`${STATE_LABEL[key]}(${key}) 상태에 켜진 BGM이 없습니다 — 게임이 BGM 카탈로그 전체를 거부합니다`); }
    return {key, label: STATE_LABEL[key] || key, tracks: list,
      screens: byScreen.filter(([, s]) => s === key).map(([k]) => k), actions: byAction.filter(([, s]) => s === key).map(([k]) => k)};
  });
  for (const [screen, state] of [...byScreen, ...byAction]) if (!states.some(s => s.key === state && s.tracks.some(t => t.enabled)))
    bad(`화면 ${screen} → 음악 상태 ${state}에 켜진 BGM 트랙이 없습니다`);

  // Map-level BGM (SoundComponent with Bgm=true) plays on map enter before any screen route picks a state.
  const mapBgm = [];
  const require = createRequire(import.meta.url);
  const {MapBuilder} = require(path.join(root, '.agents/skills/msw-general/scripts/map/msw_map_builder.cjs'));
  const {UIBuilder} = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));
  for (const file of walk(path.join(root, 'map'), '.map')) {
    const map = MapBuilder.read(file);
    for (const entity of map.listEntities().filter(e => e.componentNames.split(',').includes('MOD.Core.SoundComponent'))) {
      const body = map.component(entity.path, 'MOD.Core.SoundComponent');
      const ruid = String(body.AudioClipRUID?.DataId || body.AudioClipRUID || '');
      mapBgm.push({map: path.basename(file, '.map'), file: rel(file), ruid, bgm: body.Bgm === true, playOnEnable: body.PlayOnEnable === true,
        volume: Number(body.Volume ?? 1), enabled: body.Enable !== false,
        audio: sound(ruid), link: linkOf(ruid, `${path.basename(file)} SoundComponent.AudioClipRUID`)});
    }
  }

  // ---- UI cues, validated like BuildAudioCues (one bad row rejects every cue).
  const cueRows = tryLoad('AudioCueData.csv', warn);
  const cueKeys = new Set(cueRows.map(r => r.cueKey));
  const mluaFiles = walk(path.join(root, 'RootDesk'), '.mlua');
  const sources = mluaFiles.map(f => ({file: rel(f), lines: readText(f).split('\n')}));
  const calls = []; // {cue, file, line, owner, dynamic}
  for (const {file, lines} of sources) lines.forEach((line, i) => {
    if (/^\s*--/.test(line)) return;
    const m = line.match(/_AudioCueLogic:(Play|PlayDynamic|PlayDynamicScaled|StartLoop)\((.*)$/);
    if (!m) return;
    const cue = m[2].match(/^\s*"([A-Z][A-Z0-9_]*)"/)?.[1];
    if (cue) calls.push({cue, file, line: i + 1, owner: ownerAt(lines, i), cls: path.basename(file, '.mlua'), dynamic: m[1] !== 'Play'});
  });
  const presets = tryLoad('UIMotionPresetData.csv', warn).filter(p => p.audioCueKey);
  const presetUsers = id => sources.flatMap(({file, lines}) => lines.map((l, i) => l.includes(`"${id}"`) ? {file, line: i + 1, owner: ownerAt(lines, i), cls: path.basename(file, '.mlua')} : null)).filter(Boolean)
    .filter(u => !/UIMotionPresetCatalogLogic/.test(u.file));
  const seenCue = new Set();
  let cuesOk = cueRows.length > 0;
  const cues = cueRows.map(r => {
    const rowProblems = [];
    const override = r.allowRuidOverride === 'true';
    const num = (v, d) => { const n = Math.floor(Number(v)); return Number.isFinite(n) ? n : d; };
    if (!r.cueKey || seenCue.has(r.cueKey)) rowProblems.push('cueKey 없음/중복');
    if (!(String(r.ruid).length === 32 || (r.ruid === '' && override))) rowProblems.push('RUID가 32자가 아님');
    if (num(r.priority, -1) < 0 || num(r.maxVoices, 0) < 1 || num(r.cooldownMs, -1) < 0 || num(r.occupancyMs, -1) < 1) rowProblems.push('priority/maxVoices/cooldownMs/occupancyMs 범위 오류');
    if (!r.concurrencyGroup) rowProblems.push('concurrencyGroup 없음');
    if (!(Number(r.volumeScale) > 0 && Number(r.volumeScale) <= 1)) rowProblems.push('volumeScale이 0 초과 1 이하가 아님');
    seenCue.add(r.cueKey);
    if (rowProblems.length) { cuesOk = false; bad(`AudioCueData ${r.cueKey}: ${rowProblems.join(', ')} — 게임이 효과음 카탈로그 전체를 거부해 모든 UI 효과음이 나오지 않습니다`); }
    return {key: r.cueKey, ruid: r.ruid, override, priority: num(r.priority), group: r.concurrencyGroup, maxVoices: num(r.maxVoices),
      cooldownMs: num(r.cooldownMs), occupancyMs: num(r.occupancyMs), volume: Number(r.volumeScale), loop: r.loopAllowed === 'true', enabled: r.enabled === 'true',
      audio: r.ruid ? sound(r.ruid) : '', link: r.ruid ? linkOf(r.ruid, 'AudioCueData.ruid') : null, problems: rowProblems};
  });
  for (const c of cues) {
    c.calls = calls.filter(x => x.cue === c.key);
    c.presets = presets.filter(p => p.audioCueKey === c.key).map(p => ({id: p.presetId, note: p.maintainerNote, enabled: p.enabled === 'true', users: presetUsers(p.presetId)}));
    // AudioCueLogic.PlayDynamicScaled: an empty catalog RUID without an override never plays.
    for (const x of c.calls) if (!c.ruid && !x.dynamic) {
      const msg = `${x.cls}.${x.owner || '?'}(${x.file}:${x.line})이 ${c.key}를 RUID 없이 Play()로 불러 소리가 나지 않습니다`;
      c.problems.push(msg); bad(msg);
    }
    if (!c.enabled && (c.calls.length || c.presets.length)) c.problems.push('비활성 — 호출돼도 소리 안 남');
  }
  for (const x of calls) if (!cueKeys.has(x.cue)) bad(`${x.cls}.${x.owner || '?'}(${x.file}:${x.line})이 AudioCueData에 없는 ${x.cue}를 재생해 소리가 나지 않습니다`);
  for (const p of presets) if (!cueKeys.has(p.audioCueKey)) bad(`UIMotionPresetData ${p.presetId}: audioCueKey ${p.audioCueKey}가 AudioCueData에 없습니다`);
  const excluded = cues.filter(c => EXCLUDED_CUE.test(c.key)).map(c => c.key);

  // ---- Widget-kit click sounds (published as UI_CLICK_DYNAMIC with the style's RUID).
  const widgetSrc = sources.find(s => s.file.endsWith('UICompoundButtonStyleLogic.mlua'));
  const widgetMap = new Map();
  if (widgetSrc) {
    let section = '';
    widgetSrc.lines.forEach(l => {
      const init = l.match(/method void Init(\w+)Style\(/); if (init) section = init[1];
      const m = l.match(/SoundRUID = "([0-9a-f]{32})"/);
      if (m) { const w = widgetMap.get(m[1]) || {ruid: m[1], kinds: new Set(), count: 0}; w.kinds.add(section); w.count++; widgetMap.set(m[1], w); }
    });
  }
  const uiComponents = [];
  const output = console.log; console.log = () => {};
  try {
    for (const file of walk(path.join(root, 'ui'), '.ui')) {
      const ui = UIBuilder.read(file);
      for (const entity of ui.listEntities()) uiComponents.push(ui.find(entity.path)?.componentNames || '');
    }
  } finally { console.log = output; }
  const widgetInUse = uiComponents.some(t => /UI(Style)?(Switch|CheckBox|RadioButton|Toggle)|UICompoundButton/.test(t))
    || sources.some(s => s.lines.some(l => /AddComponent\((UI(Style)?(Switch|CheckBox|RadioButton|Toggle)|UICompoundButton)/.test(l)));
  const widgets = [...widgetMap.values()].map(w => ({ruid: w.ruid, kinds: [...w.kinds], count: w.count, inUse: widgetInUse,
    audio: sound(w.ruid), link: linkOf(w.ruid, 'UICompoundButtonStyleLogic SoundRUID')}));

  // ---- Sound rows in the shared asset catalog (PresentationAssetData, resourceType effect/bgm).
  const assetSounds = tryLoad('PresentationAssetData.csv', warn).filter(r => ['effect', 'bgm', 'voice'].includes(r.resourceType)).map(r => ({
    key: r.assetKey, name: r.displayName, ruid: r.ruid, note: r['#note'], type: r.resourceType, audio: sound(r.ruid), link: linkOf(r.ruid, `PresentationAssetData ${r.assetKey}`),
    users: sources.flatMap(({file, lines}) => lines.map((l, i) => l.includes(`"${r.assetKey}"`) ? {file, line: i + 1, owner: ownerAt(lines, i), cls: path.basename(file, '.mlua')} : null)).filter(Boolean)}));

  return {catalogOk, cuesOk, states, keepScreens: keep, mapBgm, cues: cues.filter(c => !EXCLUDED_CUE.test(c.key)), excluded, widgets, assetSounds, problems};
}

// Resource-server metadata (type, length, AI description) for every played RUID, cached for offline builds.
const API = 'https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/batch';
export async function attachSoundMeta(payload, ruids, {offline = false, cacheFile}) {
  fs.mkdirSync(path.dirname(cacheFile), {recursive: true});
  const cached = json(fs.existsSync(cacheFile) ? readText(cacheFile) : '', {});
  const ids = [...new Set(ruids.filter(r => /^[0-9a-f]{32}$/.test(r)))];
  if (!offline && ids.length) {
    try {
      const ctrl = new AbortController(); const timer = setTimeout(() => ctrl.abort(), 12000);
      const res = await fetch(API, {method: 'POST', headers: {'Content-Type': 'application/json; charset=utf-8'}, body: JSON.stringify({ids}), signal: ctrl.signal});
      clearTimeout(timer);
      if (res.ok) {
        const body = await res.json();
        for (const it of body.items || []) cached[it.id] = {type: it.type, category: it.category, length: it.payload?.length ?? null, format: it.payload?.format || '', description: it.payload?.description || ''};
        for (const id of body.notFound || []) cached[id] = {notFound: true};
        fs.writeFileSync(cacheFile, JSON.stringify(cached, null, 1));
      }
    } catch { /* keep the cached metadata */ }
  }
  const meta = Object.fromEntries(ids.map(id => [id, cached[id] || null]));
  return {...payload, meta};
}
