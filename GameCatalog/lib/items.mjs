// Items tab: every non-equipment item the game can store, named and iconed the way the game shows it.
//   ledger       ResourceLedgerData (every wallet / stackable / gold key the save can hold)
//   inventory    GrowthItemCatalogData via GrowthItemCatalogLogic.Resolve (drops, rewards, shop, inventory)
//   cargo        ManualExplorationPresentationCatalogLogic.GetRecoveredResourcePresentation + PresentationAssetData
// Run-scoped cargo (treasure_key) is not in the ledger but is listed because the dungeon inventory shows it.
import fs from 'node:fs';
import path from 'node:path';
import {tryLoad, locale, image, dataDir, readText, root, labels} from './common.mjs';
import {linkOf} from './catalog.mjs';

const has = key => Object.prototype.hasOwnProperty.call(locale(), key);
const code = rel => { try { return readText(path.join(root, rel)); } catch { return ''; } };

// Group order shown in the tab. The first matching rule wins.
const GROUPS = [
  ['LEGACY', '레거시 · 획득 불가', (l, g) => g?.enabled === 'false' || l?.category === 'LEGACY' || /^(Legacy|Retired)\b/i.test(l?.maintainerNote || '')],
  ['CURRENCY', '재화', (l, g) => l?.category === 'CURRENCY' || g?.kind === 'CURRENCY' || g?.kind === 'DIMENSION_FRAGMENT'],
  ['EXPLORATION', '탐험 자원 · 마나석 · 광석', (l, g, id) => g?.kind === 'GATHERING_MATERIAL' || /mana_stone|_ore$|^rare_resource$/.test(id)],
  ['RUN', '탐험 중 한정', (l, g, id, cargo) => !l && cargo],
  ['DUNGEON', '던전 승급 재료', (l, g) => g?.kind === 'DUNGEON_MATERIAL'],
  ['SKILL', '스킬 성장 재료', (l, g) => l?.category === 'GROWTH_STONE' || ['FRAGMENT', 'AWAKENING', 'MASTERY'].includes(g?.kind)],
  ['SKILL_STONE', '스킬석', (l, g) => g?.kind === 'SKILL_STONE'],
  ['ENGRAVING', '마법 각인', (l, g) => l?.category === 'ENGRAVING' || g?.kind === 'ENGRAVING'],
  ['TICKET', '이용권 · 토큰', (l) => l?.category === 'TICKET' || l?.category === 'COSMETIC'],
  ['OTHER', '기타 재료', () => true],
];
const STORE = {GOLD: '메소 잔액', WALLET: '지갑', STACKABLE: '보관함(스택)'};

// GetRecoveredResourcePresentation, read from the method body so the catalog follows the code.
function cargoPresentation(warn) {
  const src = code('RootDesk/MyDesk/Exploration/Catalog/ManualExplorationPresentationCatalogLogic.mlua');
  const body = (src.match(/method table GetRecoveredResourcePresentation[\s\S]*?\n\tend\n/) || [''])[0];
  const out = new Map();
  for (const m of body.matchAll(/normalized == "([a-z_]+)" then return \{([\s\S]*?)\} end/g)) {
    const text = m[2];
    const label = (text.match(/label = _PresentationCopyCatalogLogic:Text\("([^"]+)"\)/) || [])[1];
    const desc = (text.match(/description = _PresentationCopyCatalogLogic:Text\("([^"]+)"\)/) || [])[1];
    const assetKey = (text.match(/assetKey = "([^"]+)"/) || [])[1];
    out.set(m[1], {label, desc, assetKey});
  }
  if (!out.size) warn('아이템: ManualExplorationPresentationCatalogLogic.GetRecoveredResourcePresentation을 읽지 못했습니다 — 탐험 자원 표시 규칙을 코드와 다시 맞춰야 합니다');
  return out;
}

// Which data tables mention an item (as a whole token), so each card can say where it comes from.
const SKIP_REFS = /^(Locale.*|ContentLocaleKeys|ResourceLedgerData|GrowthItemCatalogData|DomainFixtureData|PersistenceCodecAliasData|.*Fixture.*)\.csv$/;
function referenceIndex(ids) {
  const files = fs.readdirSync(dataDir).filter(f => f.endsWith('.csv') && !SKIP_REFS.test(f));
  const refs = new Map(ids.map(id => [id, []]));
  const token = id => new RegExp(`(^|[^A-Za-z0-9_])${id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}([^A-Za-z0-9_]|$)`);
  const patterns = new Map(ids.map(id => [id, token(id)]));
  for (const file of files) {
    const lines = readText(path.join(dataDir, file)).split('\n').slice(1);
    for (const id of ids) {
      const re = patterns.get(id);
      const n = lines.filter(l => re.test(l)).length;
      if (n) refs.get(id).push({file: file.replace(/\.csv$/, ''), rows: n});
    }
  }
  return refs;
}

export function buildItems(warn, skillData) {
  const ledgerRows = tryLoad('ResourceLedgerData.csv', warn);
  const growthRows = tryLoad('GrowthItemCatalogData.csv', warn);
  const assets = new Map(tryLoad('PresentationAssetData.csv', warn).map(r => [r.assetKey, r]));
  const ledger = new Map(ledgerRows.map(r => [r.itemId, r]));
  const exact = new Map(growthRows.filter(r => r.matchMode === 'EXACT').map(r => [r.itemId, r]));
  const prefix = growthRows.filter(r => r.enabled === 'true' && r.matchMode === 'PREFIX');
  const fallback = growthRows.find(r => r.enabled === 'true' && r.matchMode === 'FALLBACK');
  const cargo = cargoPresentation(warn);
  // Surfaces that resolve an item through GrowthItemCatalogData (drop tooltips, rewards, shop, mail).
  const growthSurfaces = new Set(['MonsterDropData', 'ShopProductData', 'ObjectiveDefinitionData', 'SettlementRewardData', 'GeneralMailTemplateData']);

  const ids = [...new Set([...ledger.keys(), ...exact.keys(), ...cargo.keys()])];
  const refs = referenceIndex(ids);
  const skillStones = (skillData?.skills || []).filter(s => s.group === 'MONSTER' && s.acquisition);

  const items = ids.map(id => {
    const l = ledger.get(id), g = exact.get(id), c = cargo.get(id);
    const problems = [], flags = [], surfaces = [];
    const [group, groupLabel] = GROUPS.find(([, , test]) => test(l, g, id, !!c));
    const legacy = group === 'LEGACY';
    const copy = (key, fallbackText) => {
      if (!key) return fallbackText;
      if (has(key)) return locale()[key];
      if (!legacy) problems.push(`문구 없음: ${key} (게임에 키 그대로 표시)`);
      return key;
    };
    let name, description, icon = '', link = null, grade = g?.visualGrade || '';
    if (g) {
      name = copy(g.titleKey, id); description = copy(g.descriptionKey, '');
      icon = image(g.iconImageRuid);
      link = linkOf(g.iconImageRuid, `GrowthItemCatalogData ${id}.iconImageRuid`, legacy ? null : warn, `아이템 ${id}`);
      surfaces.push('인벤토리·드롭·보상·상점 (GrowthItemCatalogData)');
      if (g.enabled !== 'true') flags.push('카탈로그 행 비활성');
    }
    if (c) {
      const a = assets.get(c.assetKey);
      const cargoLink = linkOf(a?.ruid, `PresentationAssetData ${c.assetKey}`, legacy ? null : warn, `아이템 ${id}`);
      if (!a) { cargoLink.status = 'missing'; cargoLink.label = `에셋 키 ${c.assetKey} 없음`; }
      surfaces.push(`탐험 가방·정산 요약 (${c.assetKey})`);
      const cargoName = copy(c.label, id);
      if (!g) { name = cargoName; description = copy(c.desc, ''); icon = image(a?.ruid); link = cargoLink; }
      else if (a && cargoLink.status === 'linked' && link?.status === 'linked' && cargoLink.ruid !== link.ruid) flags.push('탐험 가방 아이콘이 인벤토리 아이콘과 다름');
      if (g && cargoName !== name) flags.push(`탐험 화면 이름: ${cargoName}`);
      if (!g && cargoLink.status !== 'linked' && !legacy) problems.push(`탐험 가방 아이콘: ${cargoLink.label}`);
    }
    if (!g && !c) {
      name = l?.store === 'GOLD' ? (has('ui.p2.objectives.gold') ? locale()['ui.p2.objectives.gold'] : '메소') : (fallback ? copy(fallback.titleKey, id) : id);
      description = '';
      if (l?.store !== 'GOLD') {
        icon = image(fallback?.iconImageRuid);
        link = {...linkOf(fallback?.iconImageRuid, 'GrowthItemCatalogData *(FALLBACK)'), status: 'fallback', label: '카탈로그 미등록 · 기본 아이콘'};
      }
    }
    const itemRefs = refs.get(id) || [];
    // Not in GrowthItemCatalogData but a drop / reward / shop row hands it out: those screens show the FALLBACK row.
    if (!g && !legacy && l?.store !== 'GOLD') {
      const viaGrowth = itemRefs.filter(r => growthSurfaces.has(r.file)).map(r => r.file);
      if (viaGrowth.length) problems.push(`GrowthItemCatalogData에 없어 ${viaGrowth.join('·')} 화면에서는 기본(FALLBACK) 아이콘·이름으로 표시`);
      else if (!c) problems.push('GrowthItemCatalogData에 없어 인벤토리·보상 화면에서 기본(FALLBACK) 아이콘·이름으로 표시');
    }
    if (problems.length) warn(`아이템 ${id}: ${problems.join(' / ')}`);
    if (!l && !c) flags.push('ResourceLedgerData에 없음 · 저장·지급 불가');
    if (!l && c) flags.push('저장 안 됨 · 탐험 끝나면 사라짐');
    if (l && Number(l.initialAmount)) flags.push(`시작 보유 ${l.initialAmount}`);
    if (legacy) flags.push('획득·사용 없음 · 옛 저장 호환용');
    return {id, name, description, icon, link, grade, group, groupLabel, legacy,
      store: l ? (STORE[l.store] || l.store) : '', category: l?.category || g?.kind || '', sort: Number(l?.sortOrder ?? g?.sortOrder ?? 99999),
      note: l?.maintainerNote || g?.maintainerNote || '', gradeReason: g?.visualGradeReason || '',
      surfaces, refs: itemRefs, flags, problems, enabled: !legacy};
  });

  // Five grade backgrounds compose the same taught-skill inset as the game.
  for (const p of prefix) {
    if (p.itemId === 'skill_stone.') {
      for (const grade of labels.gradeOrder) {
        const choices = skillStones.filter(s => s.grade === grade);
        const skill = choices[0];
        const asset = assets.get('UI.SKILL_STONE.' + grade);
        const gradeLabel = labels.grade[grade];
        items.push({id: p.itemId + '<skillId>:' + grade, name: gradeLabel + ' 스킬석',
          description: has(p.descriptionKey) ? locale()[p.descriptionKey] : p.descriptionKey,
          icon: image(asset?.ruid), skillIcon: skill?.icon || '', skillId: skill?.id || '',
          skillChoices: choices.map(s => ({id: s.id, name: s.name, icon: s.icon})),
          link: linkOf(asset?.ruid, 'PresentationAssetData UI.SKILL_STONE.' + grade, warn, gradeLabel + ' 스킬석'),
          grade, group: 'SKILL_STONE', groupLabel: '스킬석', legacy: false, store: '보관함(스택)', category: p.kind,
          sort: Number(p.sortOrder) + labels.gradeOrder.indexOf(grade), note: '',
          gradeReason: '가르치는 스킬의 등급에 맞는 광석과 중앙 스킬 아이콘',
          surfaces: ['창고·가방·보상·드롭·상점·스킬 관리 (SkillStoneIconPresentationLogic)'],
          refs: [], flags: [gradeLabel + ' 스킬 ' + choices.length + '종'], problems: [], enabled: true});
      }
      continue;
    }
    const problems = [];
    if (!has(p.titleKey)) problems.push(`문구 없음: ${p.titleKey}`);
    items.push({id: p.itemId + '<skillId>', name: `${has(p.titleKey) ? locale()[p.titleKey] : p.titleKey} · <스킬 이름>`,
      description: has(p.descriptionKey) ? locale()[p.descriptionKey] : p.descriptionKey, icon: image(p.iconImageRuid),
      link: linkOf(p.iconImageRuid, `GrowthItemCatalogData ${p.itemId}(PREFIX).iconImageRuid`, warn, '스킬석'), grade: '',
      group: 'SKILL_STONE', groupLabel: '스킬석', legacy: false, store: '보관함(스택)', category: p.kind, sort: Number(p.sortOrder),
      note: p.maintainerNote, gradeReason: '등급 색은 가르치는 스킬의 등급을 따름', surfaces: ['인벤토리·드롭·보상 (GrowthItemCatalogData PREFIX)'],
      refs: [], flags: [`획득 가능한 몬스터 스킬 ${skillStones.length}종마다 1종 · 스킬 탭 참고`], problems, enabled: true});
  }
  const order = GROUPS.map(g => g[0]);
  items.sort((a, b) => order.indexOf(a.group) - order.indexOf(b.group) || a.sort - b.sort || a.id.localeCompare(b.id));
  const groups = GROUPS.map(([id, label]) => ({id, label})).filter(g => items.some(i => i.group === g.id));
  return {items, groups};
}
