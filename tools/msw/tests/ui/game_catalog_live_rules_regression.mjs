import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {load, readText} from '../../../../GameCatalog/lib/common.mjs';
import {buildSkills, buildEquipment, buildDungeons, itemResolver} from '../../../../GameCatalog/lib/catalog.mjs';
import {buildShop, buildCompetitive} from '../../../../GameCatalog/lib/liveops.mjs';
import {buildEvents} from '../../../../GameCatalog/lib/events.mjs';
import {buildItems} from '../../../../GameCatalog/lib/items.mjs';

// Mutate copied, cached CSV rows only; the game files are never written.
function fixture(file, edit, check) {
  const rows = load(file), saved = structuredClone(rows);
  try { edit(rows); check(); } finally { rows.splice(0, rows.length, ...saved); }
}
const warnings = [], warn = message => warnings.push(message);
const skills = buildSkills(warn);
const dungeons = buildDungeons(warn, skills);
const competitive = buildCompetitive(warn, skills, dungeons);
const shop = buildShop(warn, skills);
const events = buildEvents(warn);
const items = buildItems(warn, skills);
const bySkill = new Map(skills.skills.map(s => [s.id, s]));

assert(!warnings.some(w => /^(리그|상점|이벤트)/.test(w)), warnings.join('\n'));
assert.equal(shop.products.find(p => p.id === 'CASH_MONTHLY_PASS').currencyKey, 'paid_dimension_crystal');
assert.equal(competitive.league.tiers.find(t => t.id === 'BRONZE').anchorPower, 2260);
assert.equal(competitive.league.tiers.find(t => t.id === 'DIAMOND').anchorPower, 6330);
assert(competitive.league.tickets.some(t => t.includes('1회 5장') && t.includes('1/2/3')));
assert.equal(competitive.league.chestRewards.length, 9);
assert.equal(competitive.league.seasonRewards.length, 25);
assert.equal(competitive.league.chestRewards.reduce((sum, r) => sum + r.probability, 0), 100);

for (const dungeon of dungeons.dungeons) {
  assert.deepEqual(dungeon.rivals.map(r => r.power), [0.9, 1, 1.1].map(p => Math.round(dungeon.recommendedPower * p)));
  for (const group of dungeon.groups.filter(g => ['HIDDEN_BOSS', 'DIMENSIONAL_BOSS'].includes(g.role))) {
    for (const entry of group.entries) {
      assert.equal(entry.skills.length, 5, `${dungeon.id} ${entry.m}`);
      assert.deepEqual(entry.skills.map(id => bySkill.get(id).bossOrder), [1, 2, 3, 4, 5]);
      assert(!entry.notes.some(note => note.includes('이하 스킬만 사용')));
    }
  }
}
const fairy = events.events.find(e => e.id === 'evt_fairy_ring');
assert(fairy.choices[0].failureStory);
assert(fairy.choices[0].failureText.includes('-12%'));
const spring = events.events.find(e => e.id === 'evt_life_spring');
assert.equal(spring.kind, 'regular');
assert.equal(spring.choices.length, 2);
assert.equal(spring.choices[1].id, 'NO');
assert(spring.choices[0].successText.includes('70%') && spring.choices[0].successText.includes('30%'));
assert(events.events.find(e => e.id === 'evt_predator_tracks').choices[0].successText.includes('50던전 틱'));
assert(!JSON.stringify(events).includes('ambush_side가 전달되지 않아'));
assert(!JSON.stringify(events).includes('undefined'));
assert(items.items.filter(i => i.flags.includes('카탈로그 행 비활성')).every(i => i.legacy && !i.enabled));

fixture('EquipmentCatalogData.csv', rows => {
  const weapon = rows.find(r => r.templateId === 'wp_rust_sword');
  weapon.powerScore = '999999'; weapon.reachMilliOverride = '1275';
}, () => {
  const weapon = buildEquipment(warn).items.find(i => i.id === 'wp_rust_sword');
  assert.equal(weapon.power, 73, 'individual item power must not override the slot-level rule');
  assert.equal(weapon.rangeMilli, 1275);
  assert(weapon.stats.some(([label, value]) => label === '사거리' && value === '1.275 월드 단위'));
});
fixture('SkillPowerScoreData.csv', rows => {
  rows.find(r => r.sourceKind === 'EQUIPMENT_WEAPON_LEVEL' && r.sourceKey === '1').powerScore = '81';
}, () => assert.equal(buildEquipment(warn).items.find(i => i.id === 'wp_rust_sword').power, 81));

fixture('GrowthItemCatalogData.csv', rows => {
  const meso = rows.find(r => r.itemId === 'gold');
  const token = rows.find(r => r.itemId === 'expedition_token');
  rows.push({...meso, itemId: 'fixture.', matchMode: 'PREFIX'});
  rows.push({...token, itemId: 'fixture.long.', matchMode: 'PREFIX'});
  rows.push({...meso, itemId: 'fixture.long.item', matchMode: 'EXACT', enabled: 'false'});
}, () => {
  const resolved = itemResolver(warn)('fixture.long.item', bySkill);
  assert.equal(resolved.name, '원정대 토큰', 'longest active prefix beats disabled exact and shorter prefix');
  assert.equal(itemResolver(warn)('engraving_scroll_low_str', bySkill).link.ruid,
    itemResolver(warn)('engraving_scroll_chaos', bySkill).link.ruid);
});

fixture('ShopProductData.csv', rows => {
  const monthly = rows.find(r => r.productId === 'CASH_MONTHLY_PASS');
  monthly.currencyKey = 'world_coin'; monthly.enabled = 'true';
}, () => {
  const messages = [];
  buildShop(m => messages.push(m), skills);
  assert(messages.some(m => m.includes('월드코인은 차원 결정 충전과 비활성')));
});
fixture('LeagueRuleData.csv', rows => {
  rows.find(r => r.ruleKey === 'TICKET_RECHARGE_AMOUNT').value = '7';
  rows.find(r => r.ruleKey === 'TICKET_RECHARGE_COST_STEP').value = '3';
}, () => {
  const tickets = buildCompetitive(warn, skills, dungeons).league.tickets;
  assert(tickets.some(t => t.includes('1회 7장') && t.includes('1/4/7')));
});
fixture('SettlementRuleData.csv', rows => {
  const rule = rows.find(r => r.ruleId === 'BOSS_TIER_SKILL_STONE_CHANCE_BP');
  const rates = JSON.parse(rule.jsonValue); rates.HIDDEN_BOSS['1'][1] = 700;
  rule.jsonValue = JSON.stringify(rates);
}, () => {
  const hidden = buildDungeons(warn, skills).dungeons.find(d => d.gradeOrder === 1).groups.find(g => g.role === 'HIDDEN_BOSS');
  const rare = hidden.entries.flatMap(e => e.drops).filter(d => d.context === 'TIER' && d.grade === 'RARE');
  assert(rare.length > 0); assert(rare.every(d => d.chance === '7%'), 'drop rates come from the rule, not dropSummary');
});
fixture('ExplorationNumericRuleData.csv', rows => {
  rows.find(r => r.ruleId === 'ALTAR_SUMMON_DELAY_TICKS').value = '2';
  rows.find(r => r.ruleId === 'ALTAR_CRYSTAL_OFFERING_COUNT').value = '7';
}, () => {
  const altars = buildEvents(warn).events.filter(e => e.kind === 'altar');
  assert.equal(altars.length, 5);
  assert(altars.every(e => e.raw.summonDelayTicks === 2 && e.raw.crystalCost === 7
    && e.systemText.includes('2틱') && e.choices[1].costText.includes('7개')));
});

// Compile all shipped template scripts and execute the production league renderer.
for (const name of ['index', 'events']) {
  const template = readText(`GameCatalog/templates/${name}.template.html`);
  for (const match of template.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)) {
    if (!match[1].includes('application/json')) new vm.Script(match[2], {filename: name + '.template.html'});
  }
}
const template = readText('GameCatalog/templates/index.template.html');
const section = template.slice(template.indexOf('function renderLeague()'), template.indexOf('function renderCompetitive()'));
const html = new Function('CT', 'ctWarn', 'esc', section + '\nreturn renderLeague();')
  (competitive, () => '', value => String(value ?? ''));
assert(html.includes('1회 5장') && html.includes('1/2/3') && html.includes('6,330'));
assert(!html.includes('별도 보상을 지급하지 않습니다'));
assert(fs.existsSync('GameCatalog/index.html'));
console.log('PASS catalog live-rule regressions: rivals, fixed boss rotation, rewards, currency, effects, power, reach, prefixes and template scripts');
