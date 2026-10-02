// Skill / equipment / dungeon tab data, read straight from the live game CSVs.
// Nothing here is cached between runs: every launch reflects the current data files.
import {tryLoad, t, json, num, pct, bpPct, image, labels, locale} from './common.mjs';

const gradeRank = g => labels.gradeOrder.indexOf(g) + 1; // COMMON=1 .. ULTIMATE=5
const round = (v, d = 2) => Math.round(Number(v) * 10 ** d) / 10 ** d;
const themeWord = {volcano: '화산', lava: '화산', glacier: '설원', snow: '설원', canyon: '협곡', underwater: '협곡', forest: '숲', ruins: '유적'};
const tagWord = {...labels.element, physical: '물리', magic: '마법'};
const signedPct = v => `${v > 0 ? '+' : ''}${round(v * 100)}%`;
const signedNum = v => `${v > 0 ? '+' : ''}${v}`;

// ---------------------------------------------------------------- in-game asset links
// Every icon carries the RUID the game itself reads and where it came from, so the HTML can flag
// missing, malformed, fallback or unloadable art the same way the Events tab does.
export function linkOf(ruidRaw, via, warn, owner) {
  const ruid = String(ruidRaw || '').replace(/^thumbnail:\/\//, '').trim().toLowerCase();
  if (!ruid) { warn?.(`${owner}: 인게임 아이콘 RUID가 비어 있습니다 (${via})`); return {status: 'missing', label: '아이콘 RUID 없음', ruid: '', via}; }
  if (!/^[0-9a-f]{32}$/.test(ruid)) { warn?.(`${owner}: RUID 형식 오류 ${ruidRaw} (${via})`); return {status: 'invalid', label: 'RUID 형식 오류', ruid: String(ruidRaw), via}; }
  return {status: 'linked', label: '인게임 연결됨', ruid, via};
}

// ---------------------------------------------------------------- items (drop icons)
// Mirrors GrowthItemCatalogLogic.Resolve: active EXACT, longest active PREFIX, then FALLBACK.
// Skill stones choose their own grade background and compose the taught skill's inset.
// ctx prefixes warnings ("드롭" by default); pass null to resolve silently and report elsewhere.
export function itemResolver(warnAll) {
  const rows = tryLoad('GrowthItemCatalogData.csv', warnAll).filter(r => r.enabled === 'true');
  const stoneAssets = new Map(tryLoad('PresentationAssetData.csv', warnAll).filter(r => r.assetKey.startsWith('UI.SKILL_STONE.')).map(r => [r.assetKey.slice(15), r]));
  const exact = new Map(rows.filter(r => r.matchMode === 'EXACT').map(r => [r.itemId, r]));
  const prefix = rows.filter(r => r.matchMode === 'PREFIX').sort((a, b) => b.itemId.length - a.itemId.length);
  const fallback = rows.find(r => r.matchMode === 'FALLBACK');
  const memo = new Map();
  return (itemId, skills, ctx = '드롭') => {
    const key = ctx + '\u0000' + itemId;
    if (!memo.has(key)) memo.set(key, resolve(itemId, skills, ctx === null ? () => {} : msg => warnAll(msg.replace(/^@/, ctx + ' '))));
    return memo.get(key);
  };
  function resolve(itemId, skills, warn) {
    // PlayerInventorySupportLogic.CanonicalEngravingScrollId precedes every growth lookup.
    if (itemId.startsWith('engraving_scroll_')) itemId = 'engraving_scroll_chaos';
    const hit = exact.get(itemId) || prefix.find(r => itemId.startsWith(r.itemId));
    const row = hit || fallback;
    const via = row ? `GrowthItemCatalogData ${row.itemId}(${row.matchMode}).iconImageRuid` : 'GrowthItemCatalogData';
    let link;
    if (!row) { warn(`@${itemId}: 아이템 카탈로그에 행도 FALLBACK 행도 없습니다`); link = {status: 'missing', label: '카탈로그 없음', ruid: '', via}; }
    else if (!hit) { warn(`@${itemId}: GrowthItemCatalogData에 등록되지 않아 기본(FALLBACK) 아이콘·이름으로 표시됩니다`); link = {...linkOf(row.iconImageRuid, via), status: 'fallback', label: '카탈로그 미등록 · 기본 아이콘'}; }
    else link = linkOf(row.iconImageRuid, via, warn, `아이템 ${itemId}`);
    const baseName = row ? t(row.titleKey, itemId) : itemId;
    if (itemId.startsWith('skill_stone.')) {
      const skill = skills?.get(itemId.slice('skill_stone.'.length));
      if (!skill) warn(`@${itemId}: 가르치는 스킬이 MonsterSkillData에 없습니다`);
      if (skill) {
        const asset = stoneAssets.get(skill.grade);
        return {name: `${baseName} · ${skill.name}`, icon: image(asset?.ruid), skillIcon: skill.icon,
          skillId: skill.id, grade: skill.grade,
          link: linkOf(asset?.ruid, `PresentationAssetData UI.SKILL_STONE.${skill.grade}`, warn, `아이템 ${itemId}`)};
      }
      // MonsterInfoTooltipPresenterLogic.ResolveItem: the catalog icon wins; the taught skill's icon only fills an empty one.
      if (!String(row?.iconImageRuid || '') && skill?.link?.status === 'linked') {
        return {name: `${baseName} · ${skill.name}`, icon: skill.icon, skillId: skill.id, grade: skill.grade,
          link: {...skill.link, label: '스킬 아이콘으로 대체', via: `${via} 비어 있음 → 스킬 ${skill.id}.iconRuid`}};
      }
      return {name: skill ? `${baseName} · ${skill.name}` : baseName, icon: image(row?.iconImageRuid), link,
        skillId: skill ? skill.id : '', grade: skill?.grade || ''};
    }
    return {name: baseName, icon: image(row?.iconImageRuid), grade: row?.visualGrade || '', link};
  }
}

// ---------------------------------------------------------------- skills
const familyLabel = {vitality: '생명', bulwark: '성채', flurry: '연격', ignition: '점화', frost: '서리', lightning: '전격',
  venom: '맹독', shadow: '그림자', gravity: '중력', resonance: '공명'};

function fillTemplate(template, params) {
  return String(template || '').replace(/\{([^}%]+)(%)?\}/g, (_, key, bp) => {
    const value = params[key];
    if (value === undefined) return `{${key}${bp || ''}}`;
    return bp ? String(Number(value) / 100) : String(value);
  });
}

export function buildSkills(warn) {
  const monsters = new Map(tryLoad('MonsterFullData.csv', warn).map(r => [r.monsterId, r]));
  const skills = [];
  for (const row of tryLoad('UniqueSkillEvolutionData.csv', warn)) {
    const params = json(row.parametersJson, {}, warn, row.stageSkillId);
    skills.push({id: row.stageSkillId, group: 'UNIQUE', grade: 'UNIQUE', gradeLabel: '고유', family: row.familyId,
      familyLabel: familyLabel[row.familyId] || row.familyId, stage: Number(row.stage), name: row.displayName,
      icon: image(row.iconRuid), link: linkOf(row.iconRuid, `UniqueSkillEvolutionData.iconRuid`, warn, `스킬 ${row.stageSkillId}`), kind: row.activationMode, kindLabel: labels.skillKind[row.activationMode] || row.activationMode,
      description: fillTemplate(row.descriptionTemplate, params), reference: row.effectReference,
      enabled: row.enabled === 'true', generation: row.generationEnabled === 'true', params, flags: row.enabled === 'true' ? [] : ['비활성']});
  }
  for (const row of tryLoad('MonsterSkillData.csv', warn)) {
    const owner = monsters.get(row.monsterId);
    const params = json(row.parametersJson, {}, warn, row.skillId);
    const bossOrder = Number(params.bossSkillOrder) || 0;
    const tier = /_g[1-5]$/.test(row.skillId);
    const flags = [];
    if (row.acquisitionEnabled !== 'true') flags.push(bossOrder ? '보스 전용 · 대원 획득 불가' : '예비 · 획득 불가');
    if (bossOrder) flags.push(`보스 순환 ${bossOrder}번`);
    else if (tier) flags.push('구형 보스 단계 스킬');
    if (!labels.grade[row.grade]) warn(`스킬: 알 수 없는 등급 ${row.grade} (${row.skillId})`);
    skills.push({id: row.skillId, group: 'MONSTER', grade: row.grade, gradeLabel: labels.grade[row.grade] || row.grade,
      name: row.displayName, icon: image(row.iconRuid), link: linkOf(row.iconRuid, `MonsterSkillData.iconRuid`, warn, `스킬 ${row.skillId}`), kind: row.kind, kindLabel: labels.skillKind[row.kind] || row.kind,
      cooldown: num(row.cooldownSec), selector: labels.selector[row.selector] || row.selector, description: row.description,
      synergy: row.synergy, ownerId: row.monsterId, ownerName: owner ? t(owner.localeKey, row.monsterName) : row.monsterName,
      drop: row.dropSummary, acquisition: row.acquisitionEnabled === 'true', tier, bossOrder, flags, params});
  }
  // MonsterSkillCatalogLogic rejects the whole catalog when two skills share one visual RUID.
  const owners = new Map();
  for (const s of skills.filter(x => x.group === 'MONSTER' && x.link.status === 'linked')) {
    const other = owners.get(s.link.ruid);
    if (other) {
      warn(`스킬 ${s.id}: 아이콘 RUID가 ${other.id}와 같습니다 — 게임이 MonsterSkillData 로드를 거부합니다(DUPLICATE_VISUAL)`);
      for (const x of [s, other]) x.link = {...x.link, status: 'duplicate', label: '다른 스킬과 아이콘 중복'};
    } else owners.set(s.link.ruid, s);
  }
  const counts = {};
  for (const s of skills) counts[s.grade] = (counts[s.grade] || 0) + 1;
  const assets = new Map(tryLoad('PresentationAssetData.csv', warn).map(r => [r.assetKey, r]));
  const statusRows = tryLoad('CombatStatusPresentationData.csv', warn).filter(r => r.enabled === 'true');
  const statusById = new Map(statusRows.map(r => [r.statusId, r]));
  const iconGroups = new Map();
  for (const row of statusRows) {
    if (['STATUS.DEFAULT.ICON', 'STATUS.DEFAULT_DEBUFF.ICON'].includes(row.iconAssetKey)) continue;
    if (!iconGroups.has(row.iconAssetKey)) iconGroups.set(row.iconAssetKey, []);
    iconGroups.get(row.iconAssetKey).push(row);
  }
  const sharedStatuses = [...iconGroups].map(([assetKey, rows]) => {
    const asset = assets.get(assetKey);
    const canonical = statusById.get(String(asset?.ownerId || '').toUpperCase()) || rows[0];
    return {id: canonical.statusId, name: t(canonical.titleLocaleKey, canonical.statusId), polarity: canonical.polarity,
      description: t(canonical.descriptionLocaleKey, ''), shared: true, icon: image(asset?.ruid),
      effects: rows.map(row => ({id: row.statusId, name: t(row.titleLocaleKey, row.statusId)})),
      link: linkOf(asset?.ruid, `CombatStatusPresentationData → ${assetKey}`, warn, `공용 상태 ${canonical.statusId}`)};
  });
  return {skills, counts, sharedStatuses};
}

// ---------------------------------------------------------------- equipment
function describeOption(o, warn, id) {
  const v = o.value, status = labels.status[o.status] || o.status, theme = themeWord[String(o.theme).toLowerCase()] || o.theme;
  switch (o.op) {
    case 'STAT_FLAT': return `${labels.stat[o.stat] || o.stat} ${signedNum(v)}`;
    case 'MAX_HP_FLAT': return `최대 HP ${signedNum(v)}`;
    case 'SHIELD_EFFECT_RATE': return `보호막 효과 ${signedPct(v)}`;
    case 'TAGGED_SKILL_DAMAGE_RATE': return `${tagWord[o.tag] || o.tag} 스킬 피해 ${signedPct(v)}`;
    case 'TAGGED_DAMAGE_RATE': return `${tagWord[o.tag] || o.tag} 피해 ${signedPct(v)}`;
    case 'PRECISION_HIT_PP': return `정밀 타격 ${signedNum(v)}%p`;
    case 'ACTIVE_ATTACK_SKILL_DAMAGE_RATE': return `액티브 공격 스킬 피해 ${signedPct(v)}`;
    case 'ACTIVE_COOLDOWN_RATE': return `액티브 재사용 대기시간 ${signedPct(v)}`;
    case 'STATUS_DURATION_RATE': return `부여하는 ${status} 지속시간 ${signedPct(v)}`;
    case 'STATUS_DURATION_FLAT_SEC': return `부여하는 ${status} 지속시간 ${signedNum(v)}초`;
    case 'STATUS_MAGNITUDE_PP': return `${status} 효과 ${signedNum(v)}%p`;
    case 'AMBUSH_DAMAGE_RATE': return `기습 피해 ${signedPct(v)}`;
    case 'INJURY_RESIST_PP': return `부상 저항 ${signedNum(v)}%p`;
    case 'STATUS_DURATION_REDUCTION_RATE': return `받는 상태이상 지속시간 -${round(v * 100)}%`;
    case 'ENVIRONMENT_DAMAGE_RATE': return `${theme} 환경 피해 ${signedPct(v)}`;
    case 'POST_COMBAT_SUPPLY_FLAT': return `${theme} 전투 후 보급 소모 ${signedNum(v)}`;
    case 'THEME_MOBILITY_PENALTY_PP': return `${theme} 이동 페널티 ${signedNum(v)}%p`;
    case 'MOVE_SUPPLY_FLAT': return `${theme} 이동 보급 소모 ${signedNum(v)}`;
    case 'HEALING_DONE_RATE': return `주는 회복량 ${signedPct(v)}`;
    case 'MAGIC_DAMAGE_RATE': return `마법 피해 ${signedPct(v)}`;
    case 'PHYSICAL_DAMAGE_RATE': return `물리 피해 ${signedPct(v)}`;
    case 'EXPLORATION_CHECK_RATE': return `탐험 판정(${(o.targets || []).join('·')}) ${signedNum(o.value_pp ?? v)}%p`;
    case 'START_MAX_SUPPLY_FLAT': return `시작 최대 보급 ${signedNum(v)}${o.party_cap ? ` (소대 합산 최대 ${o.party_cap})` : ''}`;
    case 'MINING_YIELD_RATE': return `채광량 ${signedPct(v)}`;
    case 'ELEMENT_RESIST_PP': return `${labels.element[o.element] || o.element} 저항 ${signedNum(v)}%p`;
    case 'REVEAL_ADJACENT_LINK_RISK': return '인접 통로 위험 공개';
    case 'PARTY_MOBILITY_FLAT': return `소대 이동력 ${signedNum(v)}${o.stacking === 'HIGHEST_ONLY' ? ' (소대 최고값만 적용)' : ''}`;
    case 'RARE_REWARD_WEIGHT_RATE': return `희귀 보상 가중치 ${signedPct(v)}`;
    case 'RETREAT_MOBILITY_FLAT': return `후퇴 이동력 ${signedNum(v)}`;
    case 'RETREAT_SUPPLY_COST_FLAT': return `후퇴 보급 비용 ${signedNum(v)}`;
    case 'TRACE_INTERPRETATION_LEVEL_FLAT': return `흔적 해석 단계 ${signedNum(v)}`;
    case 'EXTRA_RESOURCE_RATE_PP': return `추가 자원 확률 ${signedNum(v)}%p`;
    case 'GOOD_EVENT_WEIGHT_RATE': return `이로운 이벤트 가중치 ${signedPct(v)}`;
    default:
      warn(`장비: 번역되지 않은 옵션 ${o.op} (${id})`);
      return `${o.op} ${JSON.stringify(Object.fromEntries(Object.entries(o).filter(([k]) => k !== 'op')))}`;
  }
}

// Mirrors PresentationAssetCatalogLogic.LoadEquipmentVisualCatalog: iconImageRuid must be exactly
// thumbnail://<avatarItemRuid>, otherwise the game refuses the whole equipment visual catalog.
function equipmentLink(vis, id, warn) {
  const via = 'EquipmentVisualData.iconImageRuid';
  if (!vis) return {status: 'missing', label: '외형 데이터 없음', ruid: '', via};
  const link = linkOf(vis.avatarItemRuid, 'EquipmentVisualData.avatarItemRuid', warn, `장비 ${id}`);
  if (link.status !== 'linked') return link;
  if (vis.iconImageRuid !== 'thumbnail://' + vis.avatarItemRuid) {
    warn(`장비 ${id}: iconImageRuid(${vis.iconImageRuid || '빈 값'})가 thumbnail://avatarItemRuid와 달라 게임이 장비 외형 카탈로그 전체를 거부합니다`);
    return {status: 'invalid', label: '아이콘 계약 위반', ruid: vis.iconImageRuid || '', via};
  }
  return {...link, via};
}

export function buildEquipment(warn) {
  const visuals = new Map(tryLoad('EquipmentVisualData.csv', warn).map(r => [r.templateId, r]));
  const powerScores = new Map(tryLoad('SkillPowerScoreData.csv', warn).filter(r => r.enabled === 'true')
    .map(r => [`${r.sourceKind.toUpperCase()}:${r.sourceKey.toUpperCase()}`, Number(r.powerScore)]));
  const reaches = new Map(tryLoad('WeaponReachRuleData.csv', warn).map(r => [r.weaponType, r]));
  const combat = Object.fromEntries(tryLoad('CombatRuntimeRuleData.csv', warn).filter(r => r.enabled !== 'false').map(r => [r.ruleId, Number(r.integerValue)]));
  const items = tryLoad('EquipmentCatalogData.csv', warn).map(r => {
    const vis = visuals.get(r.templateId);
    if (!vis) warn(`장비: 외형 데이터 없음 ${r.templateId}`);
    const stats = [];
    const isWeapon = r.slot === 'WEAPON';
    if (num(r.attack) !== null) stats.push([`${labels.damageType[r.damageType] || ''} 공격력`.trim(), r.attack]);
    if (num(r.attackIntervalSec) !== null) stats.push(['공격 간격', `${r.attackIntervalSec}초`]);
    let rangeMilli = null;
    if (isWeapon) {
      const legacyRangeMilli = Math.floor(Number(r.range || 0) * combat.MILLI_PER_WORLD_UNIT);
      const type = ['GREATSWORD', 'DAGGER', 'SWORD', 'MACE', 'HAMMER', 'SPEAR', 'BOW', 'WAND', 'STAFF', 'ROD', 'FOCUS']
        .find(key => r.templateId.toUpperCase().includes(key)) || (legacyRangeMilli >= combat.EQUIPMENT_RANGED_THRESHOLD_MILLI ? 'DEFAULT_RANGED' : 'DEFAULT_MELEE');
      const reach = reaches.get(type);
      rangeMilli = Math.floor(num(r.reachMilliOverride) ?? Number(reach?.reachMilli ?? legacyRangeMilli));
      stats.push(['사거리', `${rangeMilli / combat.MILLI_PER_WORLD_UNIT} 월드 단위`]);
      if (!reach) warn(`장비 ${r.templateId}: 무기 사거리 규칙 ${type} 없음`);
    }
    if (num(r.criticalRate) !== null) stats.push(['치명타', pct(r.criticalRate)]);
    if (r.element && r.element !== 'none') stats.push(['속성', `${labels.element[r.element] || r.element} ${pct(r.elementRatio || 0)}`]);
    if (num(r.physicalReduction) !== null) stats.push(['물리 피해 경감', pct(r.physicalReduction)]);
    if (num(r.magicReduction) !== null) stats.push(['마법 피해 경감', pct(r.magicReduction)]);
    for (const [el, v] of Object.entries(json(r.elementResistJson, {}, warn, r.templateId))) stats.push([`${labels.element[el] || el} 저항`, pct(v)]);
    const options = json(r.optionsJson, [], warn, r.templateId).map(o => describeOption(o, warn, r.templateId));
    const flags = [];
    if (r.enabled !== 'true') flags.push('비활성');
    if (r.dropEnabled !== 'true') flags.push('드롭 안 됨 · 저장 호환');
    const power = powerScores.get(`EQUIPMENT_${r.slot}_LEVEL:${r.level}`) ?? 0;
    if (r.enabled === 'true' && !power) warn(`장비 ${r.templateId}: 슬롯·레벨 전투력 규칙 없음 (${r.slot} Lv${r.level})`);
    return {id: r.templateId, sort: Number(r.sortOrder), name: r.displayName, slot: r.slot, slotLabel: labels.slot[r.slot] || r.slot,
      level: Number(r.level), power, rangeMilli, icon: image(vis?.iconImageRuid || vis?.avatarItemRuid), link: equipmentLink(vis, r.templateId, warn), avatarSlot: vis?.avatarSlot || '',
      stats, options, flags, drop: r.dropEnabled === 'true', enabled: r.enabled === 'true', alias: r.legacyAlias, sourceItemId: r.sourceItemId};
  });
  items.sort((a, b) => a.level - b.level || ['WEAPON', 'ARMOR', 'ACCESSORY'].indexOf(a.slot) - ['WEAPON', 'ARMOR', 'ACCESSORY'].indexOf(b.slot) || a.sort - b.sort);
  return {items};
}

// ---------------------------------------------------------------- dungeons & monsters
// Mirrors PresentationAssetCatalogLogic.LoadMonsterVisualCatalog: stand/move/hit/die must all be plain RUIDs.
function monsterLink(v, id, warn) {
  if (!v) return {status: 'missing', label: '외형 데이터 없음', ruid: '', via: 'MonsterVisualData'};
  const link = linkOf(v.standRuid, 'MonsterVisualData.standRuid', warn, `몬스터 ${id}`);
  if (link.status !== 'linked') return link;
  const bad = ['moveRuid', 'hitRuid', 'dieRuid'].filter(k => !/^[0-9a-f]{32}$/.test(String(v[k] || '')));
  if (bad.length) {
    warn(`몬스터 ${id}: ${bad.join('·')} RUID가 비었거나 형식이 틀려 게임이 몬스터 외형 카탈로그를 거부합니다`);
    return {...link, status: 'invalid', label: `${bad.join('·')} 없음`};
  }
  return link;
}
export function buildDungeons(warn, skillData) {
  const skillMap = new Map(skillData.skills.map(s => [s.id, s]));
  const item = itemResolver(warn);
  const monsterRows = tryLoad('MonsterFullData.csv', warn);
  const monsterById = new Map(monsterRows.map(r => [r.monsterId, r]));
  const visuals = new Map(tryLoad('MonsterVisualData.csv', warn).map(r => [r.monsterId, r]));
  const drops = tryLoad('MonsterDropData.csv', warn);
  const skillsByMonster = new Map();
  for (const s of skillData.skills.filter(s => s.group === 'MONSTER')) {
    if (!skillsByMonster.has(s.ownerId)) skillsByMonster.set(s.ownerId, []);
    skillsByMonster.get(s.ownerId).push(s);
  }
  const themes = new Map(tryLoad('ContentThemeData.csv', warn).map(r => [r.themeId, r]));
  const combatRules = Object.fromEntries(tryLoad('CombatRuntimeRuleData.csv', warn).map(r => [r.ruleId, r.valueType === 'STRING' ? r.stringValue : Number(r.integerValue)]));
  const settleRules = Object.fromEntries(tryLoad('SettlementRuleData.csv', warn).map(r => [r.ruleId, r.jsonValue ? json(r.jsonValue, null, warn, r.ruleId) : Number(r.numberValue)]));
  const exploreRules = Object.fromEntries(tryLoad('ExplorationNumericRuleData.csv', warn).map(r => [r.ruleId, Number(r.value)]));
  const matchRules = Object.fromEntries(tryLoad('SnapshotMatchRuleData.csv', warn).filter(r => r.enabled === 'true').map(r => [r.ruleKey, Number(r.value)]));
  const gradeRows = tryLoad('SettlementProgressionGradeData.csv', warn).sort((a, b) => Number(a.sortOrder) - Number(b.sortOrder));
  const eliteDebuff = json(combatRules.DUNGEON_ELITE_DEBUFF_BP_JSON, {}, warn, 'DUNGEON_ELITE_DEBUFF_BP_JSON');
  const hiddenScale = json(combatRules.HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON, {}, warn, 'HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON');
  const dimScale = json(combatRules.DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON, {}, warn, 'DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON');
  const themeDrop = settleRules.THEME_DROP_RATE_BP || {};
  const extraTopPool = String(combatRules.BOSS_EXTRA_SKILL_TOP_POOL || '').split(',').map(s => s.trim()).filter(Boolean);
  const invasionBp = exploreRules.INVASION_CHANCE_BP, invasionStatBp = exploreRules.INVASION_MONSTER_STAT_BP || 10000;

  // Monster base records, shared by every dungeon that references them.
  const monsters = {};
  for (const r of monsterRows) {
    const v = visuals.get(r.monsterId);
    if (!v) warn(`몬스터: 외형 데이터 없음 ${r.monsterId}`);
    monsters[r.monsterId] = {id: r.monsterId, name: t(r.localeKey, r.displayName), kind: r.monsterKind, kindLabel: labels.monsterKind[r.monsterKind] || r.monsterKind,
      theme: r.themeId, themeLabel: labels.theme[r.themeId] || r.themeId, sourceGrade: labels.gradeByOrder[r.sourceGradeOrder] || r.sourceGrade,
      image: image(v?.standRuid, ['gif', 'png']), link: monsterLink(v, r.monsterId, warn), hp: num(r.hp), attack: num(r.attack), damageType: labels.damageType[r.damageType] || r.damageType,
      intervalSec: num(r.attackIntervalMs) / 1000, physRed: bpPct(r.physicalReductionBp || 0), magicRed: bpPct(r.magicReductionBp || 0),
      dodge: bpPct(r.dodgeBp || 0), exp: {1: num(r.experienceLOW), 2: num(r.experienceMID), 3: num(r.experienceHIGH), 4: num(r.experienceTOP)},
      skillIds: (() => {
        const owned = skillsByMonster.get(r.monsterId) || [];
        const rotation = owned.filter(s => s.bossOrder).sort((a, b) => a.bossOrder - b.bossOrder);
        return (rotation.length ? rotation : owned.filter(s => !s.tier)).map(s => s.id);
      })()};
  }
  const dropView = (row, chanceNote) => {
    const it = item(row.itemTemplateId, skillMap);
    const qty = row.minQuantity === row.maxQuantity ? row.minQuantity : `${row.minQuantity}~${row.maxQuantity}`;
    return {...it, chance: bpPct(row.chanceBp), qty, context: row.dropContext, minGrade: Number(row.minGradeOrder || 1), note: chanceNote || ''};
  };
  const dropsOf = id => drops.filter(d => d.monsterId === id);

  function entryFor(monsterId, role, weight, totalWeight, dungeon) {
    const m = monsters[monsterId];
    if (!m) { warn(`던전 ${dungeon ? dungeon.id : ''}: 몬스터 정의 없음 ${monsterId}`); return null; }
    const order = dungeon ? dungeon.gradeOrder : null;
    const notes = [];
    let rows = dropsOf(monsterId), skillIds = m.skillIds.slice(), tierDrops = [];
    const tierBoss = role === 'HIDDEN_BOSS' || role === 'DIMENSIONAL_BOSS';
    if (dungeon) {
      const context = role === 'HIDDEN_BOSS' ? 'HIDDEN' : 'BASE';
      rows = rows.filter(d => d.dropContext === context && Number(d.minGradeOrder || 1) <= order);
      if (tierBoss) {
        rows = rows.filter(d => d.itemKind !== 'SKILL_STONE'); // BossSkillLoadoutPolicy synthesizes these drops.
        if (skillIds.some(id => skillMap.get(id).bossOrder)) {
          notes.push(`모든 던전 등급에서 고유 스킬 ${skillIds.length}개를 지정 순서로 순환 사용`);
        } else {
          const maxGrade = combatRules['BOSS_TIER_SKILL_MAX_GRADE_' + order] || 5;
          skillIds = (skillsByMonster.get(monsterId) || []).filter(s => gradeRank(s.grade) <= maxGrade)
            .sort((a, b) => gradeRank(b.grade) - gradeRank(a.grade)).map(s => s.id);
          notes.push(`이 등급에서는 ${labels.grade[labels.gradeOrder[maxGrade - 1]]} 이하 스킬만 사용`);
        }
        const rates = settleRules.BOSS_TIER_SKILL_STONE_CHANCE_BP?.[role]?.[String(order)] || [];
        for (const id of skillIds) {
          const chanceBp = Math.floor(Number(rates[gradeRank(skillMap.get(id).grade) - 1]) || 0);
          if (chanceBp > 0) tierDrops.push({...item('skill_stone.' + id, skillMap), chance: bpPct(chanceBp), qty: 1, context: 'TIER', minGrade: order, note: '등급별 스킬석 · 스킬마다 독립 판정'});
        }
      }
      if (role === 'ELITE' && eliteDebuff[dungeon.id]) {
        const f = eliteDebuff[dungeon.id] / 10000;
        notes.push(`이 던전 정예 약화 ×${round(f, 4)} → HP ${Math.round(m.hp * f)} · 공격력 ${Math.round(m.attack * f)}`);
      }
      if (role === 'HIDDEN_BOSS') {
        notes.push(`히든 보스 공통 등급 규칙 적용 후 던전 보정 ×${round((hiddenScale[dungeon.id] || 10000) / 10000, 4)}`);
        const hiddenDropBp = exploreRules['MANUAL_HIDDEN_DROP_CHANCE_BP_GRADE_' + order];
        if (hiddenDropBp !== undefined && hiddenDropBp !== 10000) notes.push(`이 등급의 히든 드롭 배율 ×${hiddenDropBp / 10000}이 표시된 드롭 확률에 추가로 곱해짐`);
      }
      if (role === 'DIMENSIONAL_BOSS') notes.push(`차원 보스 공통 등급 규칙 적용 후 던전 보정 ×${round((dimScale[dungeon.id] || 10000) / 10000, 4)} · 모든 속성 중립`);
      if (role.startsWith('INVADER')) notes.push(`침략 보정 ×${invasionStatBp / 10000} → HP ${Math.round(m.hp * invasionStatBp / 10000)} · 공격력 ${Math.round(m.attack * invasionStatBp / 10000)}`);
      if (role === 'BOSS') {
        const extraGrade = json(combatRules.BOSS_EXTRA_SKILL_GRADE_JSON, {}, warn, 'BOSS_EXTRA_SKILL_GRADE_JSON')[String(order)];
        notes.push(extraGrade
          ? `런마다 ${labels.grade[extraGrade]} 몬스터 액티브 1개를 추가로 사용${extraGrade === 'ULTIMATE' ? ` (후보 ${extraTopPool.length}종)` : ''} (HP ${bpPct(combatRules.BOSS_PHASE_TWO_HP_BP || 5000)} 이하) · 추가 스킬석 ${bpPct(settleRules.BOSS_EXTRA_SKILL_STONE_CHANCE_BP || 0)}`
          : '추가 스킬 등급 규칙 없음');
      }
      if (role !== 'DIMENSIONAL_BOSS' && dungeon.dodgeBonusBp) notes.push(`협곡 회피 보너스 +${bpPct(dungeon.dodgeBonusBp)}`);
    }
    const dropList = rows.map(r => dropView(r)).concat(tierDrops);
    return {m: monsterId, role, roleLabel: labels.role[role] || role, weight: weight ?? null,
      share: totalWeight ? `${round(100 * weight / totalWeight, 1)}%` : '', exp: order ? m.exp[order] : null,
      drops: dropList, skills: skillIds, extraPool: role === 'BOSS' && order === 4 ? extraTopPool : [], notes};
  }

  const pool = tryLoad('DungeonMonsterPoolData.csv', warn), hidden = tryLoad('DungeonHiddenBossPoolData.csv', warn), dim = tryLoad('DungeonDimensionalBossPoolData.csv', warn);
  const referenced = new Set([...pool, ...hidden, ...dim].map(r => r.monsterId));
  const dungeons = tryLoad('DungeonCatalogData.csv', warn).map(r => {
    const th = themes.get(r.themeId) || {};
    const order = Number(r.gradeOrder);
    const gradeRow = gradeRows[order - 1] || {};
    const d = {id: r.dungeonId, name: r.displayName, grade: r.grade, gradeOrder: order, gradeLabel: labels.dungeonGrade[r.grade] || labels.gradeByOrder[order],
      theme: r.themeId, themeLabel: labels.theme[r.themeId] || r.themeId, recommendedPower: num(r.recommendedPower), nodeCount: num(r.nodeCount),
      durationMin: Math.round(num(r.durationMs) / 60000), environment: r.environmentSummary, enabled: r.enabled === 'true',
      weak: labels.element[th.weakElement] || '없음', attackElement: labels.element[th.combatElement] || '없음', dodgeBonusBp: num(th.monsterDodgeBonusBp) || 0};
    d.rivals = ['LOW', 'SIMILAR', 'HIGH'].map((band, i) => ({band, label: ['약함', '비슷함', '강함'][i],
      percent: matchRules['DUNGEON_' + band + '_POWER_PERCENT'],
      power: Math.round(d.recommendedPower * matchRules['DUNGEON_' + band + '_POWER_PERCENT'] / matchRules.POWER_RATIO_SCALE)}));
    d.rivalPolicy = `비슷함·강함 각 1팀은 목표 전투력 ±${matchRules.DUNGEON_USER_TOLERANCE_BP / 100}% 이내 다른 유저의 소대를 우선 사용하고, 없으면 AI로 생성합니다. AI는 출전 대원의 레벨·승급을 맞추고 기본 스탯·장비·승급별 제한 이내 스킬을 합쳐 목표를 맞춥니다. 본인 계정 대원은 상대에서 제외합니다.`;
    const groups = [];
    const addGroup = (role, label, rows, note) => {
      const total = rows.reduce((n, x) => n + Number(x.weight || 0), 0);
      const entries = rows.map(x => entryFor(x.monsterId, role, Number(x.weight), total, d)).filter(Boolean);
      if (entries.length) groups.push({role, label, note, entries});
    };
    const mine = pool.filter(p => p.dungeonId === d.id);
    for (const role of ['NORMAL', 'ELITE', 'BOSS']) addGroup(role, labels.role[role], mine.filter(p => p.monsterRole === role));
    addGroup('HIDDEN_BOSS', '히든 보스', hidden.filter(p => p.dungeonId === d.id), '제단에 제물을 바치면 출현');
    addGroup('DIMENSIONAL_BOSS', '차원 보스', dim.filter(p => p.dungeonId === d.id), '차원 침략 중 출현');
    const invaders = monsterRows.filter(m => m.monsterId.startsWith(`invader_g${order}_`));
    for (const kind of ['NORMAL', 'ELITE']) {
      const rows = invaders.filter(m => m.monsterKind === kind).map(m => ({monsterId: m.monsterId, weight: 1}));
      addGroup('INVADER_' + kind, labels.role['INVADER_' + kind], rows, kind === 'NORMAL'
        ? `탐험당 ${bpPct(invasionBp || 0)} 확률로 차원 침략 발생 시 출현`
        : `차원 침략 조우 중 ${bpPct(exploreRules.INVASION_ELITE_CHANCE_BP || 0)} 확률로 정예`);
    }
    const levels = json(gradeRow.themeEquipmentLevelWeightsJson, {}, warn, 'themeEquipmentLevelWeightsJson')[d.theme]
      || json(gradeRow.equipmentLevelWeightsJson, [], warn, 'equipmentLevelWeightsJson');
    const levelTotal = (levels || []).reduce((n, l) => n + l.weight, 0) || 1;
    const essenceId = json(gradeRow.bossEssenceItemsJson, {}, warn, 'bossEssenceItemsJson')[d.theme];
    d.rewards = {
      equipment: `일반·정예 처치당 ${bpPct(gradeRow.normalEquipmentChanceBp || 0)} · 보스 ${bpPct(gradeRow.bossEquipmentChanceBp || 0)}`,
      levels: (levels || []).map(l => `Lv${l.level} ${round(100 * l.weight / levelTotal, 1)}%`).join(' · '),
      themeRate: themeDrop[d.theme] && themeDrop[d.theme] !== 10000 ? `스킬석·장비 확률 테마 보정 ×${themeDrop[d.theme] / 10000}` : '',
      essence: essenceId ? {...item(essenceId, skillMap), note: '보스·히든 보스 처치 시 승급 정수'} : null};
    d.groups = groups;
    d.monsterIds = [...new Set(groups.flatMap(g => g.entries.map(e => e.m)))];
    return d;
  });

  // Reserve: authored monsters that no dungeon pool references (invaders are grade-pooled by ID prefix).
  const reserve = monsterRows.filter(r => !referenced.has(r.monsterId) && !/^invader_g[1-4]_/.test(r.monsterId))
    .map(r => entryFor(r.monsterId, r.monsterKind, null, 0, null)).filter(Boolean);
  const kindOrder = ['BOSS', 'ELITE', 'NORMAL'];
  reserve.sort((a, b) => kindOrder.indexOf(monsters[a.m].kind) - kindOrder.indexOf(monsters[b.m].kind) || monsters[a.m].theme.localeCompare(monsters[b.m].theme) || a.m.localeCompare(b.m));
  for (const e of reserve) e.roleLabel = `예비 ${monsters[e.m].kindLabel}`;
  return {dungeons, monsters, reserve};
}
