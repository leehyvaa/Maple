// Shop, daily missions and achievements, read the way the game reads them:
//   shop       MonetizationCatalogLogic (ShopProductData validation) + ShopUILogic (tabs, copy, icon, price)
//   objectives ObjectiveCatalogLogic (validation) + QuestAchievementUILogic (copy keys, reward text)
// Every row carries `problems` (what the player would see wrong) and icons carry `link`.
import path from 'node:path';
import {tryLoad, locale, image, json, root, readText, labels} from './common.mjs';
import {linkOf, itemResolver} from './catalog.mjs';

const code = rel => { try { return readText(path.join(root, rel)); } catch { return ''; } };
const has = key => Object.prototype.hasOwnProperty.call(locale(), key);
const text = (key, problems) => {
  if (has(key)) return locale()[key];
  problems?.push(`문구 없음: ${key}`);
  return key; // PresentationCopyCatalogLogic.Text returns the key itself when the copy is missing
};

// ---------------------------------------------------------------- shop
const SHOP_TABS = [['PACKAGE', 'ui.shop.package'], ['CASH', 'ui.shop.020'], ['SUPPLY', 'ui.shop.022'], ['CHARGE', 'ui.shop.039']];
const GRANT_KIND = {ITEM: '아이템', MONTHLY: '월정액', STARTER: '스타터 패키지', ROSTER_SLOT: '대원 정원', COSMETIC: '코스메틱'};

export function buildShop(warn, skillData) {
  const item = itemResolver(warn);
  const skills = new Map((skillData?.skills || []).map(s => [s.id, s]));
  const rows = tryLoad('ShopProductData.csv', warn);
  const ledger = new Map(tryLoad('ResourceLedgerData.csv', warn).map(r => [r.itemId, r]));
  const entitlement = new Map(tryLoad('EntitlementProductData.csv', warn).filter(r => r.walletKey).map(r => [r.walletKey, r]));
  const rules = Object.fromEntries(tryLoad('CommerceRuleData.csv', warn).map(r => [r.ruleId, Number(r.integerValue)]));
  const assets = new Map(tryLoad('PresentationAssetData.csv', warn).map(r => [r.assetKey, r]));
  const uiSrc = code('RootDesk/MyDesk/Season/UI/ShopUILogic.mlua');
  const tabs = SHOP_TABS.map(([id, key]) => ({id, key, label: text(key)}));
  for (const tab of tabs) if (!has(tab.key)) warn(`상점 탭 ${tab.id}: 탭 문구 ${tab.key}가 로케일에 없습니다`);
  if (uiSrc && !uiSrc.includes('"UI.SHOP.MONTHLY_SUPPORT_CONTRACT"')) warn('상점: ShopUILogic에서 월정액 아이콘 키를 찾지 못했습니다 — 카탈로그 규칙을 코드와 다시 맞춰야 합니다');
  const pendingLabel = text('ui.shop.monthly_pending_short');
  const seenOrder = new Set();
  const products = rows.map(r => {
    const problems = [], flags = [];
    const enabled = r.enabled === 'true';
    const validated = enabled || r.currencyKey === 'world_coin'; // MonetizationCatalogLogic validates these rows
    const rejected = msg => { warn(`상점 ${r.productId}: ${msg} — 게임이 상점 카탈로그 전체를 거부합니다`); problems.push(msg); };
    const orderKey = r.category + ':' + r.sortOrder;
    if (seenOrder.has(orderKey)) rejected(`같은 탭 안에 정렬 순서 ${r.sortOrder}가 중복`);
    seenOrder.add(orderKey);
    if (validated) {
      if (r.grantKind === 'ITEM' && !ledger.has(r.grantItemId)) rejected(`지급 아이템 ${r.grantItemId || '(빈 값)'}이 ResourceLedgerData에 없음`);
      if (r.grantKind !== 'ITEM' && r.grantItemId) rejected('ITEM이 아닌 상품에 grantItemId가 있음');
      if (r.grantKind === 'COSMETIC' && !r.cosmeticId) rejected('코스메틱 상품에 cosmeticId가 없음');
      const crystalCharge = r.category === 'CHARGE' && r.grantKind === 'ITEM' && r.grantItemId === 'dimension_crystal';
      if (r.category === 'CHARGE' && (!crystalCharge || r.currencyKey !== 'world_coin')) rejected('충전 탭은 월드코인으로 차원 결정을 충전하는 상품만 가능');
      if (r.grantKind === 'STARTER' && r.currencyKey !== 'paid_dimension_crystal') rejected('스타터는 유료 차원 결정으로 구매');
      if (r.grantKind === 'MONTHLY' && !['world_coin', 'paid_dimension_crystal'].includes(r.currencyKey)) rejected('월정액 결제 재화가 잘못됨');
      if (r.currencyKey === 'world_coin' && ((!crystalCharge && !(r.grantKind === 'MONTHLY' && !enabled)) || Number(r.maxOrderQuantity) !== 1)) rejected('월드코인은 차원 결정 충전과 비활성 구형 월정액 영수증 호환 상품만 가능(주문 수량 1)');
    }
    // ShopUILogic.ProductCopy: the starter package uses its own copy keys, everything else shop.product.<id>.<field>.
    const starter = r.productId === 'CASH_STARTER_WEAPON';
    const copyKey = f => starter ? {name: 'ui.shop.starter.name', description: 'ui.shop.starter.description_available', grant: 'ui.shop.starter.grant'}[f]
      : `shop.product.${r.productId.toLowerCase()}.${f}`;
    const copyProblems = [];
    const name = text(copyKey('name'), copyProblems);
    const description = r.category === 'CHARGE' ? '' : text(copyKey('description'), copyProblems);
    const grant = r.category === 'CHARGE' ? '' : text(copyKey('grant'), copyProblems);
    const currency = text(`shop.currency.${r.currencyKey.toLowerCase()}`, copyProblems);
    if (enabled && copyProblems.length) { warn(`상점 ${r.productId}: ${copyProblems.join(', ')} — 게임에 키 문자열이 그대로 보입니다`); problems.push(...copyProblems); }
    // ShopUILogic.ProductIconRuid
    let icon, link, iconName = '', skillIcon = '';
    const productIconKey = {CASH_MONTHLY_PASS:'UI.SHOP.MONTHLY_SUPPORT_CONTRACT', CASH_ROSTER_SLOT:'UI.SHOP.ROSTER_SLOT', CASH_WING_AURORA:'UI.SHOP.WING_AURORA_ANGEL'}[r.productId];
    if (productIconKey) {
      const a = assets.get(productIconKey);
      link = linkOf(a?.ruid, 'PresentationAssetData '+productIconKey, enabled ? warn : null, `상점 ${r.productId}`);
      icon = image(a?.ruid);
    } else {
      const iconItem = r.grantItemId || (r.category === 'CHARGE' ? 'dimension_crystal' : '');
      const it = item(iconItem, skills, null);
      icon = it.icon; link = it.link; iconName = it.name; skillIcon = it.skillIcon || '';
      if (enabled && link.status === 'fallback') {
        warn(`상점 ${r.productId}: 아이콘 항목 ${iconItem || '(grantItemId 비어 있음)'}이 GrowthItemCatalogData에 없어 기본(FALLBACK) 아이콘으로 표시됩니다`);
        link = {...link, label: iconItem ? `아이콘 미등록(${iconItem}) · 기본 아이콘` : 'grantItemId 없음 · 기본 아이콘'};
      } else if (enabled && link.status !== 'linked') warn(`상점 ${r.productId}: 아이콘 ${link.label} (${link.via})`);
    }
    if (!enabled) flags.push('판매 안 함 · 게임에 안 보임');
    const purchaseAvailable = r.currencyKey !== 'world_coin' || !!(r.worldProductId || (r.category === 'CHARGE' ? r.productId : ''));
    if (enabled && !purchaseAvailable) flags.push('월드 상품 ID 없음 · "판매 준비 중" 표시');
    const qty = Number(r.quantity);
    const details = [];
    if (r.category === 'CHARGE') details.push(`첫 구매 2배 · 1회 한정 (+${qty})`);
    if (r.grantKind === 'MONTHLY') {
      details.push(`${Math.round(Number(r.grantDurationMs) / 86400000)}일`);
      if (rules.MONTHLY_MESO_MULTIPLIER_BP) details.push(`메소 획득 ×${rules.MONTHLY_MESO_MULTIPLIER_BP / 10000}`);
      if (rules.MONTHLY_DAILY_CRYSTAL_QUANTITY) details.push(`매일 차원 결정 ${rules.MONTHLY_DAILY_CRYSTAL_QUANTITY}개`);
    }
    const cap = entitlement.get(r.grantItemId);
    if (cap) details.push(`최대 보유 ${cap.maxQuantity}`);
    if (Number(r.maxOrderQuantity) > 1) details.push(`1회 최대 ${r.maxOrderQuantity}개`);
    let preview = '';
    if (r.grantKind === 'COSMETIC') {
      const a = assets.get('COSMETIC.' + r.cosmeticId);
      if (!a) { warn(`상점 ${r.productId}: PresentationAssetData에 COSMETIC.${r.cosmeticId}가 없습니다`); problems.push(`외형 COSMETIC.${r.cosmeticId} 없음`); }
      else preview = image(a.ruid);
    }
    return {id: r.productId, category: r.category, sort: Number(r.sortOrder), name, description, grant, currency, price: Number(r.price),
      priceText: purchaseAvailable ? `${currency} ${r.price}` : pendingLabel, currencyKey: r.currencyKey, quantity: qty,
      grantKind: r.grantKind, grantKindLabel: GRANT_KIND[r.grantKind] || r.grantKind, grantItemId: r.grantItemId, iconName,
      icon, skillIcon, link, preview, enabled, flags, details, problems, csvName: r.displayName, worldProductId: r.worldProductId};
  });
  products.sort((a, b) => SHOP_TABS.findIndex(t => t[0] === a.category) - SHOP_TABS.findIndex(t => t[0] === b.category) || a.sort - b.sort);
  for (const p of products) if (!SHOP_TABS.some(t => t[0] === p.category)) { warn(`상점 ${p.id}: 탭이 없는 카테고리 ${p.category} — 게임 화면에 나오지 않습니다`); p.problems.push('표시되는 탭 없음'); }
  return {tabs, products};
}

// ---------------------------------------------------------------- objectives
const FACT = {EXPEDITION_LEVEL: '원정대 레벨', DUNGEON_CLEAR: '던전 클리어', CHARACTER_RECRUIT: '대원 영입', CHARACTER_RETIRE: '대원 은퇴',
  CHARACTER_PROMOTE: '대원 승급', LOGIN: '출석(일)', EQUIPMENT_EQUIP: '장비 장착', DAILY_POINTS: '활동 점수', FIRST_NORMAL_ESCAPE: '첫 정상 탈출'};

export function buildObjectives(warn, skillData) {
  const item = itemResolver(warn);
  const skills = new Map((skillData?.skills || []).map(s => [s.id, s]));
  const rows = tryLoad('ObjectiveDefinitionData.csv', warn);
  const ledger = new Map(tryLoad('ResourceLedgerData.csv', warn).map(r => [r.itemId, r]));
  const ids = new Set(rows.map(r => r.objectiveId));
  const knownSkill = new Set([...tryLoad('SkillCatalogData.csv', warn).map(r => r.skillId), ...tryLoad('SkillAliasData.csv', warn).map(r => r.alias), ...skills.keys()]);
  const presentName = new Map(tryLoad('SkillPresentationData.csv', warn).map(r => [r.skillId, has(r.localeKey) ? locale()[r.localeKey] : r.displayName]));
  // UI copy keys QuestAchievementUILogic asks for: every lowercase literal on a Copy(...) / copyKey line.
  const uiSrc = code('RootDesk/MyDesk/Objectives/UI/QuestAchievementUILogic.mlua');
  const copyKeys = new Set();
  for (const line of uiSrc.split('\n')) if (/Copy\(|copyKey/.test(line) && !/method string Copy/.test(line))
    for (const m of line.matchAll(/"([a-z][a-z_]*)"/g)) copyKeys.add(m[1]);
  const missingCopy = [...copyKeys].filter(k => !has('ui.p2.objectives.' + k)).sort();
  if (missingCopy.length) warn(`일일임무·업적 화면: 문구 ${missingCopy.length}개가 로케일에 없습니다 (${missingCopy.map(k => 'ui.p2.objectives.' + k).join(', ')}) — 게임에 키 문자열이 그대로 보입니다`);
  const copy = k => has('ui.p2.objectives.' + k) ? locale()['ui.p2.objectives.' + k] : 'ui.p2.objectives.' + k;
  const copyBad = k => !has('ui.p2.objectives.' + k);
  // Daily reset hour from UtcSchedulePolicyLogic.GameDayOffsetMs (KST = UTC+9).
  const offset = Number((code('RootDesk/MyDesk/Shared/Common/UtcSchedulePolicyLogic.mlua').match(/GameDayOffsetMs\s*=\s*(\d+)/) || [])[1]);
  const resetHourKst = Number.isFinite(offset) ? ((24 - offset / 3600000) + 9) % 24 : null;

  const list = rows.map(r => {
    const problems = [], flags = [];
    const rejected = msg => { warn(`${r.kind === 'QUEST' ? '일일임무' : '업적'} ${r.objectiveId}: ${msg} — 게임이 임무 카탈로그 전체를 거부합니다`); problems.push(msg); };
    const enabled = r.enabled === 'true';
    if (r.kind !== 'QUEST' && r.kind !== 'ACHIEVEMENT') rejected(`알 수 없는 kind ${r.kind}`);
    if (!r.title) rejected('title 비어 있음');
    if (!['NONE', 'DAY', 'WEEK'].includes(r.cycle)) rejected(`알 수 없는 cycle ${r.cycle}`);
    const points = Number(r.activityPoints || 0);
    if (points !== 0 && (r.kind !== 'QUEST' || r.cycle !== 'DAY' || points < 10 || points > 20)) rejected(`활동 점수 ${points}는 일일 퀘스트의 10~20만 허용`);
    const prereq = json(r.prerequisiteIdsJson, [], warn, r.objectiveId);
    for (const p of prereq) if (!ids.has(p)) rejected(`선행 목표 ${p} 없음`);
    const conditions = json(r.conditionsJson, null, warn, r.objectiveId) || [{factType: r.factType, targetValue: Number(r.targetValue)}];
    for (const c of conditions) if (!c.factType || !(Number(c.targetValue) > 0)) rejected('조건의 factType/targetValue가 잘못됨');
    const reward = json(r.rewardJson, {}, warn, r.objectiveId);
    const rewards = [];
    for (const source of ['items', 'wallet', 'stackables']) for (const [id, amount] of Object.entries(reward[source] || {})) {
      if (id === 'schemaVersion') continue;
      if (!ledger.has(id)) rejected(`보상 ${id}가 ResourceLedgerData에 없음`);
      // QuestAchievementUILogic.RewardText: gold uses the "gold" copy, everything else the growth-item name.
      const it = id === 'gold' ? null : item(id, skills, null);
      const label = id === 'gold' ? copy('gold') : it.name;
      const bad = id === 'gold' ? copyBad('gold') : it.link.status === 'fallback';
      if (bad) problems.push(id === 'gold' ? '보상 이름 문구 없음(ui.p2.objectives.gold)' : `보상 ${id} 미등록 → "${it.name}"로 표시`);
      rewards.push({id, amount, label, bad, icon: it?.icon || ''});
    }
    const choices = json(r.rewardChoicesJson, [], warn, r.objectiveId).map(c => {
      const skillId = String(c.itemId || '').startsWith('skill_stone.') ? c.itemId.slice(12) : '';
      const skill = skills.get(c.choiceId) || skills.get(skillId);
      // ObjectiveCatalogLogic checks _SkillDefinitionCatalogLogic (slot catalog + aliases + monster/unique skills);
      // QuestAchievementUILogic labels the choice with the skill's presentation name.
      if (skillId && !skill && !knownSkill.has(skillId)) rejected(`선택 보상 스킬 ${skillId} 없음`);
      const label = presentName.get(c.choiceId) || skill?.name || item(c.itemId, skills, null).name;
      return {choiceId: c.choiceId, itemId: c.itemId, amount: c.amount, skillId: skill?.id || '', label};
    });
    const titleProblems = [];
    const title = r.title.startsWith('ui.p2.') ? text(r.title, titleProblems) : r.title;
    const description = r.description.startsWith('ui.p2.') ? text(r.description, titleProblems) : r.description;
    if (titleProblems.length && enabled) { warn(`${r.kind === 'QUEST' ? '일일임무' : '업적'} ${r.objectiveId}: ${titleProblems.join(', ')}`); problems.push(...titleProblems); }
    if (!enabled) flags.push('비활성 · 게임에 안 보임');
    if (r.eligibilityKey) flags.push(`자격 조건 ${r.eligibilityKey}`);
    if (r.repeatable === 'true') flags.push(`반복 ${r.repeatLimit}회`);
    if (Number(r.startUtcMs) || Number(r.endUtcMs)) flags.push('기간 한정');
    const daily = points > 0;
    if (daily && copyBad('points')) problems.push('보상 표시 문구 없음(ui.p2.objectives.points)');
    return {id: r.objectiveId, kind: r.kind, cycle: r.cycle, group: r.parentObjectiveId, step: Number(r.step || 0), sort: Number(r.sortOrder),
      title, description, factType: r.factType, factLabel: FACT[r.factType] || r.factType,
      conditions: conditions.map(c => ({fact: FACT[c.factType] || c.factType, target: Number(c.targetValue)})),
      target: conditions.reduce((s, c) => s + Number(c.targetValue), 0), points, pointsText: daily ? `+${points}${copy('points')}` : '',
      rewards, choices, prereq, enabled, flags, problems};
  });
  const titleOf = new Map(list.map(o => [o.id, o.title]));
  for (const o of list) o.prereqTitles = o.prereq.map(p => titleOf.get(p) || p);

  const quests = list.filter(o => o.kind === 'QUEST');
  const missions = quests.filter(o => o.cycle === 'DAY' && o.factType !== 'DAILY_POINTS').sort((a, b) => a.sort - b.sort);
  const milestones = quests.filter(o => o.factType === 'DAILY_POINTS').sort((a, b) => a.target - b.target);
  const otherQuests = quests.filter(o => !missions.includes(o) && !milestones.includes(o)).sort((a, b) => a.sort - b.sort);
  const maxPoints = missions.filter(o => o.enabled).reduce((s, o) => s + o.points, 0);
  const topMilestone = Math.max(0, ...milestones.filter(o => o.enabled).map(o => o.target));
  if (topMilestone > maxPoints) warn(`일일임무: 하루 최대 활동 점수 ${maxPoints}점으로는 마지막 보상(${topMilestone}점)에 도달할 수 없습니다`);
  if (milestones.filter(o => o.enabled).length > 4) warn(`일일임무: 활동 점수 보상이 ${milestones.length}개지만 화면 칸은 4개뿐입니다(Milestone1~4)`);
  const achievements = list.filter(o => o.kind === 'ACHIEVEMENT');
  const groups = [];
  for (const a of achievements) {
    let g = groups.find(x => x.id === a.group);
    if (!g) groups.push(g = {id: a.group, label: a.factLabel, items: []});
    g.items.push(a);
  }
  for (const g of groups) g.items.sort((a, b) => a.step - b.step || a.target - b.target || a.sort - b.sort);
  const goldSum = rows => rows.filter(o => o.enabled).reduce((s, o) => s + o.rewards.filter(r => r.id === 'gold').reduce((x, r) => x + Number(r.amount), 0), 0);
  return {missions, milestones, otherQuests, maxPoints, topMilestone, resetHourKst, missingCopy: missingCopy.map(k => 'ui.p2.objectives.' + k),
    achievementGroups: groups, achievementCount: achievements.filter(a => a.enabled).length, achievementGold: goldSum(achievements),
    dailyGold: goldSum(milestones)};
}


// ---------------------------------------------------------------- competitive rewards
// Champions (ChampionsLeagueCatalogLogic + ChampionsRewardDomainLogic + HeadquartersChampionsPresenterLogic),
// alliance war (AllianceWarDomainLogic.ClaimPersonal + EndgameApplicationLogic.ClaimAllianceWar) and the
// expedition league (LeagueTierData / LeagueRuleData + match chests + regular-season rank rewards).
const STAGE = {PRELIMINARY: '예선', MAIN_TOURNAMENT: '본선', FINALS: '결승'};
const IDENTITY_KIND = {emblem: '연맹 문장', hallBackground: '연맹 홀 배경', trophy: '트로피', monument: '기념비'};
const OPPONENT = {GENERATED: 'AI 원정대', USER_GHOST: '현재 다이아 유저의 등록 주력 3명 우선 · 부족분 AI'};

export function buildCompetitive(warn, skillData, dungeonData) {
  const item = itemResolver(warn);
  const skills = new Map((skillData?.skills || []).map(s => [s.id, s]));
  const ledger = new Map(tryLoad('ResourceLedgerData.csv', warn).map(r => [r.itemId, r]));
  const entitlement = new Map(tryLoad('EntitlementProductData.csv', warn).filter(r => r.walletKey).map(r => [r.walletKey, r]));
  const wallet = (key, amount) => {
    // The competitive reward screens print text only (no reward icons), so the catalog mirrors that.
    const label = key === 'gold' ? locale()['ui.p2.objectives.gold'] || '메소' : has(`shop.currency.${key}`) ? locale()[`shop.currency.${key}`] : entitlement.get(key)?.displayName || item(key, skills, null).name;
    return {key, amount: Number(amount), label};
  };
  const ruleMap = (file, k, v) => Object.fromEntries(tryLoad(file, warn).filter(r => r.enabled !== 'false').map(r => [r[k], Number(r[v])]));

  // ---- champions
  const cRules = ruleMap('ChampionsRuleData.csv', 'ruleKey', 'value');
  const rewardRows = tryLoad('ChampionsRewardData.csv', warn);
  const rewardByTier = {};
  // MonetizationCatalogLogic.LoadChampionsRewards: walletKey must be GOLD (ledger store) or already in walletDefaults
  // (enabled entitlement wallets + shop currencies + WALLET-store grant items), and never expedition_token.
  const walletDefaults = new Set([...entitlement.keys()].filter(k => entitlement.get(k).enabled === 'true'));
  for (const s of tryLoad('ShopProductData.csv', warn)) if (s.enabled === 'true' || s.currencyKey === 'world_coin') {
    walletDefaults.add(s.currencyKey);
    if (s.grantItemId && ledger.get(s.grantItemId)?.store === 'WALLET') walletDefaults.add(s.grantItemId);
  }
  for (const r of rewardRows) {
    if (r.enabled !== 'true') continue;
    const isGold = ledger.get(r.walletKey)?.store === 'GOLD';
    if (r.walletKey === 'expedition_token' || (!walletDefaults.has(r.walletKey) && !isGold))
      warn(`챔피언스 보상 ${r.rewardTier}: ${r.walletKey}는 챔피언스 보상으로 지급할 수 없는 재화입니다(메소 또는 지갑 재화만, 원정대 토큰 금지) — 게임이 상점·수익 카탈로그 전체를 거부합니다`);
    (rewardByTier[r.rewardTier] ||= []).push({...wallet(r.walletKey, r.quantity), sort: Number(r.sortOrder)});
  }
  for (const list of Object.values(rewardByTier)) list.sort((a, b) => a.sort - b.sort);
  const leagues = tryLoad('ChampionsLeagueData.csv', warn).filter(r => r.enabled === 'true').sort((a, b) => a.sortOrder - b.sortOrder);
  const trackName = {TRACK_A: text('ui.headquarters.074'), TRACK_B: text('ui.headquarters.075')};
  const tiers = tryLoad('ChampionsRewardTierData.csv', warn).filter(r => r.enabled === 'true').sort((a, b) => a.sortOrder - b.sortOrder);
  const presenter = code('RootDesk/MyDesk/Expedition/Presentation/HeadquartersChampionsPresenterLogic.mlua');
  const rawTierShown = /guaranteed_reward"\)[\s\S]{0,80}tostring\(tier\)/.test(presenter) && !presenter.includes('champions.reward.tier');
  if (rawTierShown) warn('챔피언스: 운영실 화면이 확정보상을 보상 등급 ID(TIER_FINAL_1ST 등) 그대로 표시합니다 — champions.reward.tier.* 문구가 로케일에 있지만 코드가 쓰지 않고, 실제 보상 내용도 보여 주지 않습니다');
  const tracks = leagues.map(l => {
    const rows = tiers.filter(t => t.leagueId === l.leagueId).map(t => {
      const problems = [];
      if (!rewardByTier[t.rewardTier]) { warn(`챔피언스 ${l.leagueId} ${t.stageId}: 보상 등급 ${t.rewardTier}가 ChampionsRewardData에 없습니다 — 게임이 챔피언스 카탈로그를 거부합니다`); problems.push(`보상 등급 ${t.rewardTier} 없음`); }
      if (Number(t.maxPlacement) > (cRules.MATCH_PLAYER_COUNT || 6)) { warn(`챔피언스 ${l.leagueId} ${t.stageId}: 등수 ${t.maxPlacement}가 한 판 인원 ${cRules.MATCH_PLAYER_COUNT}을 넘습니다`); problems.push('등수 범위 초과'); }
      const tierKey = 'champions.reward.tier.' + t.rewardTier.replace(/^TIER_/, '').toLowerCase();
      const title = t.rewardTier === 'TIER_FINAL_1ST' ? {id: `CHAMPIONS_${l.leagueId}_CHAMPION`, label: text('champions.reward.title.champion')} : null;
      return {stage: t.stageId, stageLabel: has('champions.stage.' + t.stageId.toLowerCase()) ? locale()['champions.stage.' + t.stageId.toLowerCase()] : STAGE[t.stageId] || t.stageId,
        placement: t.minPlacement === t.maxPlacement ? `${t.minPlacement}위` : `${t.minPlacement}~${t.maxPlacement}위`, tier: t.rewardTier,
        tierLabel: has(tierKey) ? locale()[tierKey] : t.rewardTier, gameShows: rawTierShown ? t.rewardTier : (has(tierKey) ? locale()[tierKey] : t.rewardTier),
        rewards: rewardByTier[t.rewardTier] || [], title, note: t.operatorNote, problems};
    });
    for (const st of Object.keys(STAGE)) if (!rows.some(r => r.stage === st)) warn(`챔피언스 ${l.leagueId}: ${STAGE[st]} 보상 행이 없습니다 — 게임이 챔피언스 카탈로그를 거부합니다`);
    const limits = l.leagueId === 'TRACK_B' ? [`개별 어빌 ≤ ${cRules.TRACK_B_ABILITY_MAX}`, `장비 레벨 ≤ ${cRules.TRACK_B_EQUIP_LEVEL_MAX}`] : ['제한 없음'];
    return {id: l.leagueId, name: trackName[l.leagueId] || l.leagueId, dungeonGrade: labels.dungeonGrade[l.dungeonGrade] || l.dungeonGrade,
      difficulty: Number(l.difficultyBp) / 100, limits, rows};
  });
  const day = ms => Math.round(Number(ms) / 86400000 * 10) / 10;
  const champions = {tracks, rawTierShown,
    totalDays: day(cRules.REGISTRATION_DURATION_MS + cRules.PRELIM_DURATION_MS + cRules.MAIN_DURATION_MS + cRules.FINALS_DURATION_MS + cRules.SETTLEMENT_DURATION_MS),
    schedule: [['명단 제출', day(cRules.REGISTRATION_DURATION_MS)], ['예선', day(cRules.PRELIM_DURATION_MS)], ['본선', day(cRules.MAIN_DURATION_MS)], ['결승', day(cRules.FINALS_DURATION_MS)], ['정산·수령', day(cRules.SETTLEMENT_DURATION_MS)]],
    progression: [`예선 최대 ${cRules.PRELIM_MATCH_LIMIT}판 · ${cRules.PRELIM_QUALIFY_RANK_MAX}위 안에 들면 본선`, `본선 최대 ${cRules.MAIN_MATCH_LIMIT}판 · ${cRules.MAIN_QUALIFY_RANK_MAX}위 안에 들면 결승`, `결승 ${cRules.FINALS_MATCH_LIMIT}판`, `한 판 ${cRules.MATCH_PLAYER_COUNT}개 원정대 · 명단 ${cRules.ROSTER_SIZE}명`],
    claimHistory: tryLoad('CommerceRuleData.csv', warn).find(r => r.ruleId === 'CHAMPIONS_CLAIM_HISTORY_LIMIT')?.integerValue || ''};

  // ---- alliance war
  const scoring = Object.fromEntries(tryLoad('AllianceWarScoringData.csv', warn).map(r => [r.ruleId, {value: Number(r.numberValue), note: r.maintainerNote}]));
  const aRules = Object.fromEntries(tryLoad('AllianceRuleData.csv', warn).map(r => [r.ruleId, r.valueType === 'BOOLEAN' ? r.boolValue === 'true' : Number(r.numberValue)]));
  const warSrc = code('RootDesk/MyDesk/Alliance/Domain/AllianceWarDomainLogic.mlua'), claimSrc = code('RootDesk/MyDesk/Endgame/Application/EndgameApplicationLogic.mlua');
  const divisor = scoring.WAR_REWARD_DIVISOR?.value;
  const currency = /AddGoldOnce\(rewardOperationId,\s*result\.reward/.test(claimSrc) ? 'gold'
    : (claimSrc.match(/AddWalletOnce\(rewardOperationId,\s*\{\s*([a-z_]+)\s*=\s*result\.reward/) || [])[1];
  if (!divisor) warn('연합전: AllianceWarScoringData에 WAR_REWARD_DIVISOR가 없습니다 — 개인 보상을 계산할 수 없습니다');
  if (!/WAR_REWARD_DIVISOR/.test(warSrc) || !currency) warn('연합전: 개인 보상 계산식(AllianceWarDomainLogic)이나 지급 재화(EndgameApplicationLogic)를 코드에서 찾지 못했습니다 — 카탈로그 규칙을 코드와 다시 맞춰야 합니다');
  const warCurrency = wallet(currency || 'expedition_token', 0);
  const examples = [20, 100, 300, 600, 1000, 2000].map(s => ({score: s, reward: Math.max(1, Math.floor(s / (divisor || 1)))}));
  const prefixes = [['RESOURCE_', '자원 확보'], ['REST_', '휴식처 발견'], ['ESCAPE_PORT_', '탈출구 발견'], ['HIDDEN_ROUTE_', '숨은 길 발견'], ['TRAP_', '함정 정보'],
    ['BOSS_', '최종 보스'], ['ESCAPE_', '보스 후 탈출'], ['COOPERATION_', '협력'], ['PARTY_', '소대 지표'], ['CURRENT_HP', '소대 지표'], ['WAR_', '보상']];
  const scoringGroups = [];
  for (const [id, v] of Object.entries(scoring)) {
    const label = (prefixes.find(([p]) => id.startsWith(p)) || [0, '기타'])[1];
    let g = scoringGroups.find(x => x.label === label); if (!g) scoringGroups.push(g = {label, rules: []});
    g.rules.push({id, value: v.value, note: v.note});
  }
  const alliance = {divisor, currency: warCurrency, examples, scoringGroups,
    objectives: tryLoad('AllianceWarObjectiveData.csv', warn).filter(r => r.enabled === 'true').map(r => ({id: r.objectiveId, difficulty: `${r.difficultyMin}~${r.difficultyMax}`, note: r.maintainerNote})),
    route: [`출정 소대 최대 ${aRules.WAR_PARTY_LIMIT}개`, `경로 목표 ${aRules.WAR_ROUTE_NODE_COUNT}개 + 최종 보스(${aRules.WAR_BOSS_NODE_INDEX}번째)`, `보스전 동결 전투원 ${aRules.WAR_SNAPSHOT_COMBATANT_COUNT}명`],
    identities: tryLoad('AllianceIdentityData.csv', warn).filter(r => r.enabled === 'true' && r.defaultOwned !== 'true').map(r => ({id: r.itemId, kind: IDENTITY_KIND[r.category] || r.category,
      conditions: [Number(r.treasuryCost) ? `금고 ${r.treasuryCost} 소모` : '', Number(r.bossRequired) ? `보스 기록 ${r.bossRequired}` : '', Number(r.cooperationRequired) ? `협력 기록 ${r.cooperationRequired}` : ''].filter(Boolean)})),
    missions: tryLoad('AllianceMissionData.csv', warn).filter(r => r.enabled === 'true').map(r => ({id: r.missionId, cadence: r.cadence === 'DAILY' ? '매일' : r.cadence,
      score: Number(r.score), treasury: Math.floor(Number(r.score) / (aRules.MISSION_TREASURY_DIVISOR || 1))})),
    attendance: aRules.ATTEND_CONTRIBUTION, shopCount: tryLoad('AllianceShopData.csv', warn).length, competitiveBuff: aRules.COMPETITIVE_BUFF_ALLOWED};

  // ---- expedition league
  const lRules = ruleMap('LeagueRuleData.csv', 'ruleKey', 'value');
  const tierRows = tryLoad('LeagueTierData.csv', warn).filter(r => r.enabled === 'true').sort((a, b) => a.tierOrder - b.tierOrder);
  const tierIds = new Set(tierRows.map(r => r.tierId));
  const dungeons = dungeonData?.dungeons || [];
  const leagueApplicationSrc = code('RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua');
  const leagueSettlementSrc = code('RootDesk/MyDesk/League/Application/LeagueApplicationSupportLogic.mlua');
  const chestSrc = code('RootDesk/MyDesk/League/Domain/LeagueRewardChestDomainLogic.mlua');
  const tokenLimit = Number(chestSrc.match(/property integer MaxExpeditionTokenReward\s*=\s*(\d+)/)?.[1]);
  const chestSlotLimit = Number(chestSrc.match(/property integer MaxSlotCount\s*=\s*(\d+)/)?.[1]);
  const chestRows = tryLoad('LeagueRewardChestData.csv', warn).filter(r => r.enabled === 'true');
  const chestWeight = chestRows.reduce((sum, r) => sum + Number(r.weight), 0);
  const chestIds = new Set();
  const positiveInteger = value => Number.isSafeInteger(Number(value)) && Number(value) > 0;
  const chestCount = lRules.REWARD_CHEST_COUNT;
  if (!positiveInteger(chestCount) || chestCount > chestSlotLimit) warn('리그: 보상 상자 개수가 게임의 허용 범위와 다릅니다');
  if (!chestRows.length || !positiveInteger(chestWeight)) warn('리그: 활성 보상 상자 표가 비었거나 추첨 가중치가 잘못됐습니다');
  const chestRewards = chestRows.map(r => {
    const store = ledger.get(r.itemId)?.store;
    if (!r.rewardId || chestIds.has(r.rewardId) || !r.labelKey || !positiveInteger(r.amount) || !positiveInteger(r.weight))
      warn(`리그: 보상 상자 ${r.rewardId || '(ID 없음)'}의 ID·문구·수량·가중치가 잘못됐습니다`);
    chestIds.add(r.rewardId);
    if (!['GOLD', 'WALLET'].includes(store)) warn(`리그: 보상 상자 ${r.rewardId}는 메소 또는 지갑 재화만 지급할 수 있습니다`);
    if (r.itemId === 'expedition_token' && Number(r.amount) > tokenLimit) warn(`리그: 보상 상자 ${r.rewardId}의 토큰이 ${tokenLimit}개 제한을 넘습니다`);
    if (!has(r.labelKey)) warn(`리그: 보상 상자 ${r.rewardId}의 이름 ${r.labelKey}가 로케일에 없습니다`);
    return {id: r.rewardId, itemId: r.itemId, label: text(r.labelKey), amount: Number(r.amount),
      icon: image(r.iconRuid), weight: Number(r.weight), probability: Number(r.weight) / chestWeight * 100};
  });
  const seasonBands = new Map();
  for (const r of tryLoad('LeagueSeasonRewardData.csv', warn).filter(r => r.enabled === 'true')) {
    const minimum = Number(r.minRank), maximum = Number(r.maxRank), amount = Number(r.amount);
    if (r.rewardKind !== 'SEASON' || !tierIds.has(r.tierId) || !positiveInteger(minimum)
      || !positiveInteger(maximum) || maximum < minimum || !positiveInteger(amount))
      warn(`리그: 시즌 보상 ${r.tierId} ${r.minRank}~${r.maxRank}위의 등급·종류·순위·수량이 잘못됐습니다`);
    if (!['GOLD', 'WALLET', 'STACKABLE'].includes(ledger.get(r.itemId)?.store))
      warn(`리그: 시즌 보상 ${r.tierId} ${r.itemId}는 지급 가능한 원장 아이템이 아닙니다`);
    const key = `${r.tierId}:${minimum}:${maximum}`;
    if (!seasonBands.has(key)) seasonBands.set(key, {tierId: r.tierId,
      tierName: text('league_tier.' + r.tierId.toLowerCase()), minRank: minimum, maxRank: maximum, items: new Map()});
    const band = seasonBands.get(key);
    band.items.set(r.itemId, (band.items.get(r.itemId) || 0) + amount);
    if ((band.items.get('expedition_token') || 0) > tokenLimit) warn(`리그: 시즌 보상 ${key}의 토큰 합계가 ${tokenLimit}개 제한을 넘습니다`);
  }
  const seasonRewards = [...seasonBands.values()];
  for (const [index, band] of seasonRewards.entries()) {
    if (seasonRewards.slice(0, index).some(other => other.tierId === band.tierId
      && band.minRank <= other.maxRank && band.maxRank >= other.minRank))
      warn(`리그: 시즌 보상 ${band.tierId}의 순위 구간이 겹칩니다`);
    band.items = [...band.items].map(([id, amount]) => wallet(id, amount));
  }
  if (!leagueSettlementSrc.includes('_LeagueRewardChestDomainLogic:Roll()')
    || !leagueApplicationSrc.includes('method table PickRewardChest(')
    || !leagueApplicationSrc.includes('_LeagueSeasonRewardDomainLogic:Deliver(domains, data)'))
    warn('리그: 경기 상자·시즌 순위 보상 지급 경로가 카탈로그가 읽는 코드와 달라졌습니다');
  const leagueTiers = tierRows.map(r => {
    const problems = [];
    if (r.nextTierId && !tierIds.has(r.nextTierId)) { warn(`리그 ${r.tierId}: 다음 등급 ${r.nextTierId}가 없습니다 — 게임이 리그 카탈로그를 거부합니다`); problems.push('다음 등급 없음'); }
    if (r.prevTierId && !tierIds.has(r.prevTierId)) { warn(`리그 ${r.tierId}: 이전 등급 ${r.prevTierId}가 없습니다 — 게임이 리그 카탈로그를 거부합니다`); problems.push('이전 등급 없음'); }
    const gradeDungeons = dungeons.filter(d => d.enabled && d.grade === r.dungeonGrade);
    const anchorPower = gradeDungeons.length ? Math.round(gradeDungeons.reduce((sum, d) => sum + d.recommendedPower, 0) / gradeDungeons.length) : 0;
    if (!anchorPower) warn(`리그 ${r.tierId}: 상대 AI 기준을 계산할 활성 던전이 없습니다`);
    const key = 'league_tier.' + r.tierId.toLowerCase();
    if (!has(key)) { warn(`리그 ${r.tierId}: 등급 이름 ${key}가 로케일에 없어 화면에 ${r.tierId}가 그대로 보입니다`); problems.push(`문구 없음: ${key}`); }
    // PLAYOFF_ENABLED=0 empties every tier's playoff band in the game (LeagueCatalogLogic.ApplyPlayoffSwitch).
    const playoffOn = Number(lRules.PLAYOFF_ENABLED) === 1 && Number(r.playoffPromoteSlots);
    const promote = Number(r.promoteDirectRank) ? `1~${r.promoteDirectRank}위 직행 승격` + (playoffOn ? ` · ${r.playoffFromRank}~${r.playoffToRank}위 플레이오프(${lRules.PLAYOFF_MATCH_COUNT}경기 합산, ${r.playoffPromoteSlots}팀 승격)` : Number(r.playoffPromoteSlots) ? ' · 플레이오프 일시 중지' : '') : '승격 없음(최상위)';
    const relegate = r.hasRelegation === 'true' ? `${r.relegateFromRank}위 이하 강등` : '강등 없음';
    return {id: r.tierId, name: has(key) ? locale()[key] : r.tierId, order: Number(r.tierOrder), dungeonGrade: labels.dungeonGrade[r.dungeonGrade] || r.dungeonGrade,
      dungeons: gradeDungeons.map(d => d.name), anchorPower,
      opponent: `${OPPONENT[r.opponentSource] || r.opponentSource} ${lRules.TEAM_COUNT - 1}팀 · AI 전투력 ${anchorPower.toLocaleString()} (${labels.dungeonGrade[r.dungeonGrade] || r.dungeonGrade} 던전 평균 권장 전투력) · 시즌 동안 고정`,
      promote, relegate, next: r.nextTierId, note: r.operatorNote, problems};
  });
  const league = {tiers: leagueTiers, chestCount, chestRewards, seasonRewards,
    points: Array.from({length: lRules.MATCH_TEAM_COUNT}, (_, i) => ({rank: i + 1, points: lRules['PLACEMENT_POINT_' + (i + 1)]})),
    season: [`${lRules.TEAM_COUNT}팀 리그 · 정규 ${lRules.REGULAR_ROUND_COUNT}라운드`, `한 경기 ${lRules.MATCH_TEAM_COUNT}팀 동시 진입 · 출전 대원 ${lRules.ROSTER_SIZE}명`],
    rivalPolicy: 'AI는 출전 대원의 레벨·승급을 맞추고 기본 스탯, 장비, 허용된 스킬 슬롯을 합쳐 목표 전투력을 구성합니다. 다이아 첫 진입에서 주력 3명을 등록하며 다른 다이아 유저에게 그 3명이 상대 팀으로 등장합니다. 본인 계정 대원은 상대 팀에서 제외합니다.',
    tickets: [`매일 ${lRules.TICKET_DAILY_GRANT}장 무료(미접속일도 상한까지 누적)`, `최대 ${lRules.TICKET_MAX}장 보유`, `추가 충전 1회 ${lRules.TICKET_RECHARGE_AMOUNT}장 · 차원 결정 ${Array.from({length: lRules.TICKET_RECHARGE_DAILY_LIMIT}, (_, i) => lRules.TICKET_RECHARGE_COST + i * lRules.TICKET_RECHARGE_COST_STEP).join('/')}개 순서로 소모(하루 ${lRules.TICKET_RECHARGE_DAILY_LIMIT}회 · 상한 초과 시 불가)`],
    score: [['정상 탈출 기본', lRules.SCORE_ESCAPE_BASE], ['탐험 실패 기본', lRules.SCORE_FAILED_BASE], ['회수 자원 ×', lRules.SCORE_RESOURCE_COEFFICIENT], ['원정대 토큰 ×', lRules.SCORE_TOKEN_COEFFICIENT], ['보스 처치', lRules.SCORE_BOSS_BONUS], ['라이벌 격파 ×', lRules.SCORE_RIVAL_DEFEAT_COEFFICIENT]].filter(([, v]) => v != null)};
  return {champions, alliance, league};
}
