// Events tab data. Port of the former output/event-illustration-review/build-review.mjs.
// Differences: returns data instead of writing files, and unknown data (new effect ops,
// missing art or locale keys) becomes a visible warning instead of aborting the build,
// so a freshly edited CSV still opens in the catalog.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {createRequire} from 'node:module';
import {root, catalogDir, dataDir, readText, load, tryLoad, locale, labels, image} from './common.mjs';

const artDir = path.join(catalogDir, 'assets/events');
const presenterFile = 'RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua';
const eventUiFile = 'ui/ManualExplorationUI.ui';
const EVENT_ILLUSTRATION_PATH = 'ScreenRoot/EventRoot/Window/Illustration';
const ALTAR_ILLUSTRATION_PATH = 'ScreenRoot/EventRoot/Window/AltarPanel/Illustration';

// Reads what the game actually shows. Regular/flower events: the presenter resolves
// PresentationAssetData "EVENT.<eventId>.ILLUSTRATION" into the Window/Illustration sprite.
// Altar: HiddenBossAltarPresenter shows the RUID baked into AltarPanel/Illustration in the .ui.
function readGameArtLinks(warn) {
  const assets = new Map(tryLoad('PresentationAssetData.csv', warn)
    .filter(r => r.category === 'EVENT' && r.slot === 'ILLUSTRATION').map(r => [r.ownerId, String(r.ruid || '').toLowerCase()]));
  for (const v of tryLoad('PresentationAssetVariantData.csv', warn)) {
    if (/^EVENT\..+\.ILLUSTRATION$/.test(v.logicalAssetKey || '')) warn(`이벤트: ${v.logicalAssetKey}에 플랫폼별 변형 행이 있어 PC/모바일 그림이 다를 수 있습니다`);
  }
  const code = fs.existsSync(path.join(root, presenterFile)) ? readText(path.join(root, presenterFile)) : '';
  const codeLinked = /"EVENT\."\s*\.\.\s*eventId\s*\.\.\s*"\.ILLUSTRATION"/.test(code) && /EventIllustration/.test(code);
  if (!codeLinked) warn(`이벤트: ${presenterFile}에서 EVENT.<eventId>.ILLUSTRATION 연결 코드를 찾지 못했습니다. 인게임에 그림이 표시되지 않을 수 있습니다`);
  let uiHasEventSlot = false, altarUiRuid = '';
  try {
    const require = createRequire(import.meta.url);
    const {UIBuilder} = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));
    const quiet = console.log; console.log = () => {};
    let ui;
    try { ui = UIBuilder.read(path.join(root, eventUiFile)); } finally { console.log = quiet; }
    uiHasEventSlot = ui.getComponent(EVENT_ILLUSTRATION_PATH, 'MOD.Core.SpriteGUIRendererComponent') != null;
    const altar = ui.getComponent(ALTAR_ILLUSTRATION_PATH, 'MOD.Core.SpriteGUIRendererComponent');
    altarUiRuid = String(altar?.ImageRUID?.DataId || altar?.ImageRUID || '').replace(/^thumbnail:\/\//, '').toLowerCase();
  } catch (error) { warn(`이벤트: ${eventUiFile} 읽기 실패 (${error.message})`); }
  if (!uiHasEventSlot) warn(`이벤트: ${eventUiFile}에 ${EVENT_ILLUSTRATION_PATH} 스프라이트가 없습니다. 인게임에 그림이 표시되지 않을 수 있습니다`);
  return {assets, codeLinked: codeLinked && uiHasEventSlot, altarUiRuid};
}

export function buildEvents(warn) {
  const loc = locale();
  const t = key => { if (loc[key]) return loc[key]; warn(`이벤트: 한국어 문구 없음 ${key}`); return key; };
  const locFile = key => {
    for (const file of fs.readdirSync(dataDir).filter(f => /^Locale.*Data\.csv$/.test(f))) {
      if (load(file).some(r => r.Key === key)) return file;
    }
    return '?';
  };
  const eventRows = tryLoad('EventData.csv', warn), choiceRows = tryLoad('EventChoiceData.csv', warn);
  const art = JSON.parse(readText(path.join(artDir, 'prompts.json')));
  const artMap = new Map(art.map(a => [a.id, a]));
  const themes = labels.theme;
  const stats = labels.stat;
  const difficulties = {EASY: '쉬움', NORMAL: '보통', HARD: '어려움', SPECIAL: '특수', NONE: '없음'};
  const aggregation = {HIGHEST: '소대 최고값', AVERAGE: '소대 평균값', SUM: '소대 합계', TOTAL: '소대 합계', NONE: '판정 없음', SENSE_THREE_MEMBER: '소대 평균값'};
  const nature = {GOOD: '이득', RISK: '위험', TRADE: '거래', NEUTRAL: '중립'};
  const resources = {expedition_token: loc['shop.currency.expedition_token'] || '원정 토큰', low_ore: '하급 광석', high_ore: '상급 광석', rare_resource: '희귀 자원'};
  const resourceKeys = new Map(tryLoad('GrowthItemCatalogData.csv', warn).filter(r => r.enabled === 'true' && r.matchMode === 'EXACT').map(r => [r.itemId, r.titleKey]));
  const pct = x => `${Math.round(Number(x) * 10000) / 100}%`;
  const signed = x => (Number(x) >= 0 ? '+' : '') + x;
  const resource = id => loc[resourceKeys.get(id)] || loc[`ui.growthitem.${id}.name`] || resources[id] || id;
  const numeric = Object.fromEntries(tryLoad('ExplorationNumericRuleData.csv', warn).map(r => [r.ruleId, Number(r.value)]));

  function describe(op, cost = false) {
    const v = op.value, r = resource(op.resource_id || op.resourceId);
    switch (op.op) {
      case 'SUPPLY_FLAT': return `보급품 ${cost ? '-' + Math.abs(v) : signed(v)}`;
      case 'RESOURCE_FLAT': return `${r} ${cost ? '-' + Math.abs(v) : signed(v)}`;
      case 'RESOURCE_RANGE': return `${r} +${v[0]}~${v[1]}`;
      case 'RESOURCE_FLAT_CHANCE': return `${pct(op.rate)} 확률로 ${r} +${v}`;
      case 'RESOURCE_RATE_LOSS': return `탐험 중 회수한 ${r}의 ${pct(op.rate)} 손실 (계산량 최소 ${op.min} / 최대 ${op.max}, 보유량 하한 적용)`;
      case 'PARTY_HEAL_MAX_HP_RATE': return `소대 HP 회복 · 최대 HP의 ${pct(v)}`;
      case 'PARTY_FULL_RECOVERY': return '파티 전원의 경상·중상과 체력 완전 회복';
      case 'PARTY_MAX_HP_DAMAGE_RATE': return `소대 HP 피해 · 최대 HP의 ${pct(v)}`;
      case 'TARGET_MAX_HP_DAMAGE_RATE': return `대상 HP 피해 · 최대 HP의 ${pct(v)}`;
      case 'DROP_SKILL_STONE': return `${pct(op.rate)} 확률로 스킬석 1개 예약 · 등급은 해당 던전 일반 몬스터 기준`;
      case 'ROLL_EQUIPMENT_DROP': return `장비 드롭 ${op.count}회 판정 예약`;
      case 'ROLL_EQUIPMENT_DROP_KEEP_HIGHEST': return `장비 ${op.rolls}회 판정 후 최상위 ${op.keep}개 유지`;
      case 'ROLL_INJURY': return '부상 판정 예약';
      case 'CONSUME_ACTION': return `행동 게이지 -${op.value * (numeric.MANUAL_EVENT_ACTION_GAUGE_UNIT || 1)} (${op.value}행동 단위)`;
      case 'RUN_MODIFIER': return `${op.duration_ticks || 50}던전 틱 동안 주는 피해 +${pct(op.damage_done_rate || 0)} · 주는 회복량 +${pct(op.healing_done_rate || 0)}`;
      case 'MOBILITY_FLAT': return `이동력 ${signed(v)} · ${op.count > 0 ? op.count + '던전 틱' : '이번 탐험 동안'}`;
      case 'NEXT_COMBAT_START_STATUS': return `${op.duration_ticks || 50}던전 틱 동안 ${labels.status[op.status] || op.status} 적용`;
      case 'TIMED_COMBAT_STATUS': {
        const effect = {TEMP_DAMAGE_TAKEN: '받는 피해', TEMP_DAMAGE_DONE: '주는 피해', TEMP_HEALING_DONE: '주는 회복량'}[op.status];
        const magnitude = (op.magnitude_bp || 0) / 10000;
        return effect ? `${op.duration_ticks}던전 틱 동안 ${effect} ${magnitude >= 0 ? '+' : ''}${pct(magnitude)}`
          : `${op.duration_ticks}던전 틱 동안 ${labels.status[op.status] || op.status} 적용`;
      }
      case 'ELITE_DROP_RATE': case 'NEXT_ELITE_DROP_RATE': return `${op.duration_ticks || 50}던전 틱 동안 정예 드롭 보너스 +${pct(v)}`;
      case 'REVEAL_NODES': return `주변 ${op.radius}칸 노드 정보 공개`;
      case 'REVEAL_MAP_FIELDS': return '전체 맵 노드 종류·연결 통로 공개';
      case 'REVEAL_NEXT_NODE_TYPE': return '정예 노드 공개';
      case 'REMOVE_ALL_TRACES': return '현재 소대의 흔적 모두 제거';
      case 'START_MONSTER_ENCOUNTER': return `일반 몬스터 전투 발생${op.ambush_side ? ' (데이터: 몬스터 기습)' : ''}`;
      case 'START_ELITE_ENCOUNTER': return `정예 전투 발생${op.ambush_side ? ' (데이터: 몬스터 기습)' : ''}`;
      case 'ENVIRONMENT_DAMAGE_IMMUNITY': return `${themes[String(op.theme).toUpperCase()] || op.theme} 환경 피해 면역 ${op.duration_ticks || 50}던전 틱`;
      case 'IGNORE_THEME_MOBILITY_PENALTY': return `설원 이동 페널티 면제 ${op.move_count}회`;
      case 'MOVE_ALONG_SELECTED_PATH': return `무료 이동 크레딧 +${op.edge_count} (선택 경로 이동용)`;
      case 'IGNORE_POST_COMBAT_SUPPLY_COST': return `협곡 전투 후 보급품 소모 ${op.count}회 면제`;
      case 'GRANT_FARM_PROFILE_RATE': return `${op.duration_ticks || 50}던전 틱 동안 탐험 파밍 배율 ×${op.value} (데이터 기준 단계 ${op.stage})`;
      case 'TRIGGER_EARTHQUAKE': return `폐쇄 가능한 통로 최대 ${numeric.MANUAL_EARTHQUAKE_CLOSE_COUNT}개 임시 폐쇄 · 기본 ${numeric.MANUAL_EARTHQUAKE_DURATION_TICKS}던전 틱 후 복구 (던전 설정으로 기간 변경 가능)`;
      case 'GRANT_TREASURE_KEY': return '보물상자 열쇠 1개 (런 1회 지급, 상자 개방 시 소모)';
      case 'EMPOWER_BOSS': return `${resource(op.item_id || op.resourceId)} +${op.quantity || v || 1}\n던전의 지배자가 분노하여 강해짐\n알림: ${t(op.notification_locale_key || 'event.empowered_boss.roar')}`;
      case 'WEIGHTED_REWARD': {
        const total = (op.entries || []).reduce((sum, e) => sum + Number(e.weight), 0);
        return `보상 중 하나 추첨${op.luck_applies_once ? ' (기본 비중 · 행운 보정 적용)' : ''}:\n` + (op.entries || []).map(e => `  ${pct(e.weight / total)} → ${(e.effects || []).map(o => describe(o)).join(' / ')}`).join('\n');
      }
      default:
        warn(`이벤트: 번역되지 않은 효과 ${op.op} (원문 표시)`);
        return `${op.op} ${JSON.stringify(Object.fromEntries(Object.entries(op).filter(([k]) => k !== 'op')))}`;
    }
  }

  const presenterPath = 'RootDesk/MyDesk/Exploration/Presentation/ManualExplorationActivityPresenterLogic.mlua';
  const domainPath = 'RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua';
  const altarSource = 'RootDesk/MyDesk/Exploration/Domain/HiddenBossAltarDomainLogic.mlua';
  const presenter = fs.existsSync(path.join(root, presenterPath)) ? readText(path.join(root, presenterPath)) : '';
  const start = presenter.indexOf('method string GetEventPromptStory'), end = presenter.indexOf('method string GetEventResultStory');
  const promptSection = start >= 0 ? presenter.slice(start, end > start ? end : undefined) : '';
  const promptKeys = new Map([...promptSection.matchAll(/(?:if|elseif) eventId == "([^"]+)" then\s*return _PresentationCopyCatalogLogic:Text\("([^"]+)"\)/g)].map(m => [m[1], m[2]]));
  const resultKeys = {evt_abandoned_cart: [207, 231], evt_collapsed_mine: [208, 233, 232], evt_sealed_chest: [209, 234], evt_wounded_scout: [210], evt_echo_merchant: [212], evt_forgotten_camp: [213, 235], evt_ancient_shrine: [214, 236], evt_lucky_fountain: [215], evt_treasure_key_cache: [216, 237], evt_fairy_ring: [217], evt_predator_tracks: [218, 238], evt_cooling_vent: [219], evt_magma_vein: [220, 240, 239], evt_rune_console: [221, 241], evt_clockwork_vault: [222, 242], evt_frozen_survivor: [223, 243], evt_cracking_ice: [224, 244], evt_air_pocket: [225], evt_sunken_altar: [226, 245], evt_dungeon_earthquake: [227]};
  const story = k => (k ? loc['ui.manual.' + k] || '' : '');
  function resultStory(row) {
    if (row.eventId === 'evt_fairy_ring') return {
      successStory: row.actionId === 'pass' ? t('event.fairy_dialogue.result.pass') : t('ui.manual.217'),
      failureStory: row.actionId === 'pass' ? '' : t('event.fairy_dialogue.result.failure'), majorStory: ''};
    if (row.eventId === 'evt_life_spring') return {
      successStory: t('event.life_spring.result.' + (row.actionId === 'pass' ? 'pass' : 'success')),
      failureStory: row.actionId === 'pass' ? '' : t('event.life_spring.result.failure'), majorStory: ''};
    let keys = resultKeys[row.eventId] || [];
    if (row.eventId.startsWith('evt_hidden_seal_')) keys = [229];
    if (row.eventId.startsWith('evt_luminous_bloom_')) keys = [228];
    if (row.eventId === 'evt_abandoned_cart' && row.actionId === 'search') keys = [206, 231];
    if (row.eventId === 'evt_echo_merchant' && row.actionId === 'medical_supply') keys = [211];
    if (row.actionId === 'detour') keys = [200];
    if (row.actionId === 'pass') keys = [{evt_collapsed_mine: 200, evt_sealed_chest: 201, evt_wounded_scout: 202, evt_echo_merchant: 203}[row.eventId] || 205];
    return {successStory: story(keys[0]), failureStory: story(keys[1]), majorStory: story(keys[2])};
  }
  const parseList = (text, label) => { try { return JSON.parse(text || '[]'); } catch { warn(`이벤트: ${label} JSON 오류`); return []; } };
  function parseChoice(row) {
    const raw = {...row, cost: parseList(row.costJson, row.choiceId + '.cost'), success: parseList(row.successJson, row.choiceId + '.success'),
      failure: parseList(row.failureJson, row.choiceId + '.failure'), majorFailure: parseList(row.majorFailureJson, row.choiceId + '.major')};
    const check = !!row.stat && row.difficulty !== 'NONE';
    return {...resultStory(row), id: row.choiceId, name: t(row.localeKey), natureLabel: nature[row.nature] || row.nature, stat: check ? row.stat : '',
      aggregation: row.aggregation, difficulty: row.difficulty, majorFailEnabled: row.majorFailEnabled === 'true',
      checkText: check ? `${stats[row.stat] || row.stat} · ${aggregation[row.aggregation] || row.aggregation} · ${difficulties[row.difficulty] || row.difficulty} 판정` : '스탯 판정 없음',
      oddsText: check ? `기준 스탯 충족 시 ${numeric.EVENT_CHECK_RECOMMENDED_BP / 100}% · 최소 ${numeric.EVENT_CHECK_BASE_BP / 100}% / ${numeric.EVENT_CHECK_CEILING_BP / 100}% 미만` : '',
      costText: raw.cost.length ? raw.cost.map(o => describe(o, true)).join('\n') : '없음',
      successText: raw.success.length ? raw.success.map(o => describe(o)).join('\n') : '별도 선택지 효과 없음',
      failureText: raw.failure.map(o => describe(o)).join('\n'), majorText: raw.majorFailure.map(o => describe(o)).join('\n'), raw};
  }
  const placeholder = {image: '', motif: '(일러스트 미배정)'};
  const links = readGameArtLinks(warn);
  const localByRuid = new Map(art.filter(a => /^[0-9a-f]{32}$/i.test(a.ruid || '')).map(a => [a.ruid.toLowerCase(), a]));
  // The card image is whatever the game resolves; the local PNG is only a high-resolution stand-in
  // looked up by that RUID, so a wrong or missing in-game link shows up here instead of in play.
  function gameArt(expectedArtId, gameRuid, via) {
    const art0 = {ruid: gameRuid || '', via};
    if (!gameRuid) {
      warn(`이벤트: ${expectedArtId} 인게임 일러스트 미연결 (${via})`);
      return {image: '', motif: '(인게임에 연결된 그림 없음)', link: {...art0, status: 'missing', label: '인게임 미연결'}};
    }
    const local = localByRuid.get(gameRuid);
    if (!local) {
      warn(`이벤트: ${expectedArtId} 인게임 RUID ${gameRuid}에 대응하는 로컬 원본 PNG가 없습니다`);
      return {image: image(gameRuid), motif: '(로컬 원본 없음 · 인게임 RUID만 확인)', link: {...art0, status: 'remote', label: '로컬 원본 없음'}};
    }
    const file = 'assets/events/' + local.image;
    if (!fs.existsSync(path.join(catalogDir, file))) warn(`이벤트: ${file} 파일이 없습니다`);
    if (local.id !== expectedArtId) {
      warn(`이벤트: ${expectedArtId}에 다른 이벤트(${local.id})의 그림이 연결되어 있습니다`);
      return {image: file, motif: local.motif, link: {...art0, status: 'mismatch', label: `다른 그림 연결됨 (${local.id})`}};
    }
    if (!links.codeLinked && via !== 'ui') {
      return {image: file, motif: local.motif, link: {...art0, status: 'code', label: '데이터만 있음 · 표시 코드 미연결'}};
    }
    return {image: file, motif: local.motif, link: {...art0, status: 'linked', label: '인게임 연결됨'}};
  }
  const events = eventRows.map((row, i) => {
    const isSeal = !!row.hiddenBossTriggerId, requiresBinary = !!row.promptLocaleKey,
      isFlower = row.eventId.startsWith('evt_luminous_bloom_'), kind = isSeal ? 'seal' : isFlower ? 'flower' : 'regular';
    const a = gameArt(row.eventId, links.assets.get(row.eventId), `PresentationAssetData EVENT.${row.eventId}.ILLUSTRATION`);
    const key = row.promptLocaleKey || promptKeys.get(row.eventId) || (isSeal ? 'ui.manual.196' : null);
    if (!key) warn(`이벤트: 도입 이야기 연결 없음 ${row.eventId}`);
    const authoredChoices = choiceRows.filter(c => c.eventId === row.eventId).sort((x, y) => Number(x.sortOrder) - Number(y.sortOrder)).map(parseChoice);
    // BuildActivity gives promptLocaleKey events the first authored choice + generated NO.
    const choices = authoredChoices.slice(0, requiresBinary ? 1 : 2);
    if (!choices.length) warn(`이벤트: 선택지 없음 ${row.eventId}`);
    const notes = [];
    if (isSeal) notes.push('이 테마의 A·B 사건은 하급부터 최상급까지 같은 내용과 삽화를 사용합니다.');
    if (row.eventId === 'evt_wounded_scout' || row.eventId === 'evt_frozen_survivor') notes.push('인물 대신 남겨진 장비로 표현했습니다. 그림만 보고 구조 사건을 떠올릴 수 있는지 확인하세요.');
    if (row.eventId === 'evt_echo_merchant') notes.push('상인 대신 거래 물품과 저울로 표현했습니다. 상인 이벤트로 읽히는지 확인하세요.');
    if (choices.some(c => JSON.stringify(c.raw.success).includes('DROP_SKILL_STONE'))) notes.push('이벤트 스킬석은 보상 생성 시 해당 던전 일반 몬스터 기준 등급을 사용합니다. 선택지 JSON의 grade는 실제 지급 등급을 지정하지 않습니다.');
    if (choices.some(c => JSON.stringify(c.raw.failure).includes('ambush_side'))) notes.push('실패 효과의 ambush_side를 전투 예약에 전달하여 몬스터 기습으로 시작합니다.');
    if (!isSeal && row.eventId !== 'evt_dungeon_earthquake' && (requiresBinary || choices.length === 1)) {
      choices.push({successStory: t(row.eventId === 'evt_life_spring' ? 'event.life_spring.result.pass' : row.eventId === 'evt_fairy_ring' ? 'event.fairy_dialogue.result.pass' : isFlower ? 'ui.manual.204' : row.eventId === 'evt_sealed_chest' ? 'ui.manual.201' : row.eventId === 'evt_echo_merchant' ? 'ui.manual.203' : 'ui.manual.205'),
        id: requiresBinary ? 'NO' : 'PASS', name: t(requiresBinary ? 'ui.manual.event.no' : 'ui.manual.event.pass'), natureLabel: '기본 선택', stat: '',
        checkText: '스탯 판정 없음 · 게임이 자동 추가', oddsText: '', costText: '없음', successText: '이벤트를 진행하지 않고 지나감',
        failureText: '', majorText: '', majorFailEnabled: false, raw: {generatedBy: 'DungeonEventLogic.BuildActivity', action: requiresBinary ? 'NO' : 'PASS'}});
    }
    const themeKey = row.themeId === 'CANYON' ? 'underwater' : String(row.themeId).toLowerCase();
    const e = {id: row.eventId, number: i + 1, title: t(row.localeKey), theme: row.themeId, themeLabel: themes[row.themeId] || row.themeId, kind,
      kindLabel: isSeal ? '봉인의 전조 ' + row.hiddenBossTriggerId : isFlower ? '지배자의 분노' : '탐험 이벤트', tierLabel: isSeal ? '하급~최상급 공통' : '',
      weight: Number(row.weight), story: key ? t(key) : '', storyKey: key || '', notification: row.notificationLocaleKey ? t(row.notificationLocaleKey) : '',
      systemText: isSeal ? '구형 저장 이벤트의 호환 정의입니다. A+B 봉인 조건으로 히든 보스를 소환하는 기능은 폐지되었습니다. 현재 히든 보스는 제단에 제물을 바쳐 소환합니다.' : '',
      image: a.image, artId: row.eventId, motif: a.motif, link: a.link, sharedImage: isSeal,
      legacyIds: isSeal ? ['low', 'mid', 'up', 'top'].map(tier => `evt_hidden_seal_dun_${tier}_${themeKey}_${String(row.hiddenBossTriggerId).toLowerCase()}`) : [],
      notes, choices, source: `EventData.csv / EventChoiceData.csv / ${key ? locFile(key) : '?'} (${key}) / ManualExplorationActivityPresenterLogic.GetEventPromptStory / DungeonEventLogic`,
      raw: {event: row, choices: choices.map(c => c.raw), authoredChoices: authoredChoices.map(c => c.raw)}};
    e.searchText = [e.title, e.id, e.themeLabel, e.kindLabel, e.tierLabel, e.story, e.notification, e.motif, ...notes,
      ...choices.map(c => [c.name, c.checkText, c.costText, c.successText, c.failureText, c.majorText, c.successStory, c.failureStory, c.majorStory].join(' '))].join(' ');
    return e;
  });
  const covered = choiceRows.filter(c => eventRows.some(e => e.eventId === c.eventId)).length;
  if (covered !== choiceRows.length) warn(`이벤트: 이벤트에 연결되지 않은 선택지 ${choiceRows.length - covered}개`);

  const altarDataRuid = links.assets.get('evt_altar') || '';
  if (altarDataRuid && links.altarUiRuid && altarDataRuid !== links.altarUiRuid) {
    warn(`이벤트: 제단 그림이 UI(${links.altarUiRuid})와 PresentationAssetData(${altarDataRuid})에서 서로 다릅니다. 인게임은 UI 값을 표시합니다`);
  }
  const altarArt = gameArt('evt_altar', links.altarUiRuid, 'ui');
  const summonDelayTicks = numeric.ALTAR_SUMMON_DELAY_TICKS, crystalCost = numeric.ALTAR_CRYSTAL_OFFERING_COUNT;
  if (!Number.isInteger(summonDelayTicks) || !Number.isInteger(crystalCost)) warn('이벤트: 제단 소환 지연·결정 제물 규칙을 읽지 못했습니다');
  for (const theme of ['FOREST', 'LAVA', 'SNOW', 'RUINS', 'CANYON']) {
    const flowerId = 'luminous_bloom_' + (theme === 'CANYON' ? 'underwater' : theme.toLowerCase());
    const flower = resource(flowerId);
    const choice = (id, name, cost, success) => ({id, name, costText: cost, successText: success, successStory: id === 'CHOICE_3' ? '' : t('event.altar.summoning'),
      failureText: '', majorText: '', stat: '', checkText: '스탯 판정 없음', natureLabel: '제단 선택', oddsText: '', majorFailEnabled: false, raw: {command: 'EVENT_CHOICE', argument: id}});
    const e = {id: 'evt_altar_' + theme.toLowerCase(), number: events.length + 1, title: t('event.altar.title'), theme, themeLabel: themes[theme], kind: 'altar',
      kindLabel: '제단 · 제물 소환', tierLabel: '하급~최상급 공통', weight: null, story: t('event.altar.body'), storyKey: 'event.altar.body',
      notification: t('event.altar.summoning'), image: altarArt.image, artId: 'evt_altar', link: {...altarArt.link, via: `${eventUiFile} ${ALTAR_ILLUSTRATION_PATH}`},
      motif: altarArt.motif, sharedImage: true, legacyIds: [], flower,
      systemText: `기존 이벤트 노드 1개를 제단으로 교체합니다. 제물을 바친 뒤 던전 경과 ${summonDelayTicks}틱에 같은 제단에서 섬광과 함께 고대의 몬스터가 나타납니다. 대기 중 이동할 수 있으며, 소환은 던전당 한 번입니다. 소환을 예약한 뒤에는 다른 소대가 다시 올라가도 제단 선택창이나 알림이 뜨지 않고, 사용 버튼도 사라집니다. 처치 후에도 재소환할 수 없습니다.`,
      notes: ['다른 탐험대와 싸워 승리하면 원한 서린 결정 1개를 탐험 인벤토리에 획득합니다.', '꽃 채집 시 던전의 지배자가 강화되는 기존 효과는 유지됩니다. 꽃을 가진 AI도 제단으로 이동해 제물을 바칩니다.', '필요 아이템이 없거나 다른 소대가 소환을 시작한 경우 제물 버튼은 어두워지고 클릭할 수 없습니다.'],
      choices: [choice('CHOICE_1', t('event.altar.flower').replace('{0}', flower), flower + ' 1개 소모', `${summonDelayTicks}던전 틱 후 제단에서 고대의 몬스터 출현`),
        choice('CHOICE_2', t('event.altar.crystal').replace(/\d+/, String(crystalCost)), `원한 서린 결정 ${crystalCost}개 소모`, '꽃 대신 결정으로 동일한 소환 진행'),
        choice('CHOICE_3', t('event.altar.pass'), '없음', '제물을 바치지 않고 떠남 · 나중에 다시 이용 가능')],
      source: altarSource + ' / ExplorationNumericRuleData.csv / LocaleAdventureData.csv', raw: {nodeType: 'ALTAR', flowerId, crystalId: 'resentment_crystal', flowerCost: 1, crystalCost, summonDelayTicks}};
    e.searchText = [e.title, e.id, e.themeLabel, e.story, e.systemText, e.notification, ...e.notes, ...e.choices.map(c => c.name + ' ' + c.costText + ' ' + c.successText)].join(' ');
    events.push(e);
  }
  for (const a of art) if (!fs.existsSync(path.join(artDir, a.image))) warn(`이벤트: 이미지 파일 없음 ${a.image}`);

  const hashFiles = ['EventData.csv', 'EventChoiceData.csv', 'EventEffectData.csv', 'ExplorationNumericRuleData.csv'].map(f => 'RootDesk/MyDesk/Data/Catalogs/' + f).concat([presenterPath, domainPath, altarSource]);
  const source = hashFiles.filter(p => fs.existsSync(path.join(root, p))).map(p => ({path: p, sha256: crypto.createHash('sha256').update(fs.readFileSync(path.join(root, p))).digest('hex')}));
  const counts = {all: events.length, regular: events.filter(e => e.kind === 'regular' || e.kind === 'flower').length,
    altar: events.filter(e => e.kind === 'altar').length, flower: events.filter(e => e.kind === 'flower').length,
    linked: events.filter(e => e.link?.status === 'linked').length, linkProblems: events.filter(e => e.link?.status !== 'linked').length};
  return {sourceDate: new Date().toISOString().slice(0, 10), generatedAt: new Date().toISOString(), eventCount: events.length,
    uniqueImageCount: new Set(events.map(e => e.image).filter(Boolean)).size, authoredChoiceCount: choiceRows.length, counts, events, source};
}
