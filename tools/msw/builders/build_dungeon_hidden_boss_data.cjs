const fs = require("node:fs");
const path = require("node:path");
const { readCsv, serializeCsv, existingTextFormat } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const OUT = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");

function table(name) {
  return readCsv(path.join(OUT, `${name}.csv`));
}

function write(name, headers, rows) {
  const target = path.join(OUT, `${name}.csv`);
  fs.writeFileSync(target, serializeCsv(headers, rows, existingTextFormat(target, { bom: true })), "utf8");
}

const messages = {
  DUN_LOW_FOREST: [
    ["이끼에 반쯤 파묻힌 비석을 일으켜 세우자, 숲 깊은 곳에서 오래 잠든 짐승의 울음이 번져 옵니다.", "When the moss-buried stele is raised, the cry of a long-sleeping beast rolls through the forest."],
    ["모닥불감으로 고른 속 빈 고목을 베는 순간, 뿌리 아래에서 거대한 무언가가 몸을 뒤척이며 땅을 울립니다.", "The moment a hollow dead tree is felled for firewood, something immense shifts beneath its roots and shakes the earth."],
  ],
  DUN_MID_FOREST: [
    ["독버섯 군락을 걷어 내자 봉인 문양이 새겨진 돌이 드러나고, 수관 전체가 낮게 신음합니다.", "Clearing the venomous mushrooms reveals a seal-carved stone, and the whole canopy groans."],
    ["검게 말라붙은 덩굴을 불태우자 연기 너머의 거대한 그림자가 고개를 돌립니다.", "As the blackened vines burn, a colossal shadow beyond the smoke turns its head."],
  ],
  DUN_UP_FOREST: [
    ["깨진 정령상의 눈을 맞춰 끼우자 새소리가 한순간 끊기고, 숲속에서 뿔나팔 같은 포효가 울립니다.", "Restoring the broken spirit statue's eye silences every bird before a horn-like roar answers from the woods."],
    ["수액으로 굳은 제단을 닦아 내자 세계수의 뿌리가 심장처럼 뛰기 시작합니다.", "Cleaning the sap-caked altar makes the world-tree roots begin to beat like a heart."],
  ],
  DUN_TOP_FOREST: [
    ["세계수 뿌리를 죄던 쇠사슬 하나를 풀자, 심연 아래에서 나무껍질을 긁는 소리가 치솟습니다.", "Releasing one chain from the world-tree root sends the scrape of claws rising from the abyss below."],
    ["제단의 검은 씨앗을 깨뜨리자 거목 전체가 비틀리고, 봉인지의 숨결이 거칠어집니다.", "Breaking the altar's black seed twists the great tree, and the sealed hollow begins to breathe."],
  ],
  DUN_LOW_LAVA: [
    ["용암 틈을 막고 있던 흑요석 쐐기를 뽑자, 동굴 아래에서 용광로 같은 숨소리가 새어 나옵니다.", "Pulling the obsidian wedge from a lava fissure releases a furnace-like breath from below."],
    ["꺼져 가는 분화구에 불씨를 던지자 붉은 균열이 사방으로 번지고 지맥이 크게 요동칩니다.", "A cinder tossed into the dying crater sends red cracks racing outward as the magma veins convulse."],
  ],
  DUN_MID_LAVA: [
    ["용암 단층에 박힌 룬 사슬을 끊자, 바위벽 너머에서 쇳소리 섞인 포효가 터집니다.", "Breaking the runic chain embedded in the lava fault unleashes a metallic roar beyond the rock wall."],
    ["막힌 열기 배출구를 열자 불기둥이 솟고, 마그마 깊은 곳의 거대한 박동이 빨라집니다.", "Opening the blocked heat vent raises a pillar of fire and quickens a massive pulse deep in the magma."],
  ],
  DUN_UP_LAVA: [
    ["화산 심장부의 냉각석을 치우자 용암이 역류하며, 불길 속 눈동자 하나가 떠오릅니다.", "Removing the cooling stone makes the lava reverse, and a single eye opens within the flames."],
    ["재로 덮인 제단에 불을 붙이자 산 전체가 숨을 들이마시듯 수축합니다.", "Igniting the ash-covered altar makes the entire mountain contract as if drawing breath."],
  ],
  DUN_TOP_LAVA: [
    ["발록의 용광로를 봉한 못을 뽑자 쇳물이 검게 식고, 불길 뒤편에서 사슬 끊어지는 소리가 납니다.", "Pulling a nail from the Balrog forge turns molten iron black, followed by chains snapping behind the flames."],
    ["꺼지지 않는 화염에 봉인문을 태우자 용광로 바닥이 갈라지며 거대한 발굽 소리가 울립니다.", "Burning the seal script in undying flame splits the forge floor and summons the thunder of enormous hooves."],
  ],
  DUN_LOW_SNOW: [
    ["눈더미 속 얼음 종을 울리자 메아리가 돌아오지 않고, 먼 설원에서 굶주린 울음이 답합니다.", "Ringing the ice bell beneath the snow brings no echo, only a hungry howl from the distant white."],
    ["얼어붙은 사슴뿔을 제단에서 떼어 내자 발밑 빙판에 거대한 발자국이 번져 갑니다.", "Removing the frozen antler from the altar sends gigantic footprints spreading beneath the ice."],
  ],
  DUN_MID_SNOW: [
    ["빙결 요새의 봉인 깃발을 내리자 성벽 너머에서 눈보라가 한 점으로 모여듭니다.", "Lowering the fortress seal-banner draws the blizzard beyond the wall into a single point."],
    ["서리 낀 감옥문을 녹이자 안쪽은 비어 있고, 천장 위에서 무거운 발톱 소리가 움직입니다.", "Thawing the frostbound cell reveals it empty while heavy claws begin moving above the ceiling."],
  ],
  DUN_UP_SNOW: [
    ["눈보라 속 석상의 입에서 얼음 마개를 빼자, 협곡 전체에 낮은 포효가 메아리칩니다.", "Removing the ice stopper from the statue's mouth sends a low roar through the entire gorge."],
    ["만년설 아래의 푸른 불씨를 꺼뜨리자 빙벽이 갈라지고 거대한 그림자가 몸을 일으킵니다.", "Extinguishing the blue ember beneath the eternal snow cracks the ice wall as a vast shadow rises."],
  ],
  DUN_TOP_SNOW: [
    ["백룡 설봉의 비늘 문장을 뒤집자 하늘의 구름이 소용돌이치며 산정이 흔들립니다.", "Turning over the scale sigil on White Dragon Peak spirals the clouds and shakes the summit."],
    ["얼음 왕좌에 박힌 검을 뽑자 산 아래에서 잠든 날갯짓이 눈사태처럼 밀려옵니다.", "Drawing the sword from the ice throne sends the beat of sleeping wings surging upward like an avalanche."],
  ],
  DUN_LOW_RUINS: [
    ["석문 곁의 빠진 룬 조각을 끼우자 닫힌 회랑 안에서 거대한 톱니가 한 칸 돌아갑니다.", "Replacing the missing rune beside the stonegate turns a colossal gear once inside the sealed corridor."],
    ["먼지 덮인 수호상에 손을 대자 모든 석상의 시선이 동시에 지하를 향합니다.", "Touching the dust-covered guardian makes every stone gaze turn toward the depths at once."],
  ],
  DUN_MID_RUINS: [
    ["멈춘 룬 기계에 동력을 넣자 봉인 수치가 하나 사라지고, 회랑 끝에서 쇠발굽이 울립니다.", "Powering the stalled rune engine erases one seal mark and awakens iron footsteps at the corridor's end."],
    ["회전식 함정의 축을 반대로 돌리자 벽 속 깊은 곳에서 잠금장치가 풀리는 소리가 이어집니다.", "Turning the trap axle backward sends a chain of locks opening deep inside the walls."],
  ],
  DUN_UP_RUINS: [
    ["고대 기록판의 지워진 이름을 복원하자 서고의 모든 문서가 한꺼번에 떨립니다.", "Restoring the erased name on the ancient tablet makes every document in the archive tremble."],
    ["봉인 장치의 붉은 렌즈를 빼내자 기록 보관소 아래에서 거대한 석관이 열립니다.", "Removing the red lens from the seal mechanism opens a massive sarcophagus beneath the archive."],
  ],
  DUN_TOP_RUINS: [
    ["차원의 문에서 마지막 봉인 문자를 지우자 틈 너머의 무언가가 문을 안쪽에서 두드립니다.", "Erasing the final glyph from the dimensional gate makes something knock from the other side."],
    ["심층부의 역회전 장치를 작동시키자 공간이 접히고, 보이지 않는 거체가 통로를 긁습니다.", "Starting the reverse mechanism folds the passage as an unseen giant scrapes against it."],
  ],
  DUN_LOW_UNDERWATER: [
    ["산호에 묻힌 조개 봉인을 열자 물살이 멎고, 침수 통로 끝에서 둔탁한 울음이 번집니다.", "Opening the shell seal buried in coral stills the current and carries a dull cry through the flooded passage."],
    ["빛나는 해초를 베어 내자 바닥의 모래가 원형으로 꺼지며 거대한 숨구멍이 드러납니다.", "Cutting away the luminous kelp sinks the sand in a circle, exposing an enormous breathing hole."],
  ],
  DUN_MID_UNDERWATER: [
    ["가라앉은 신전의 종을 울리자 물고기 떼가 달아나고, 신전 아래에서 굵은 사슬이 당겨집니다.", "Ringing the sunken temple bell scatters the fish as a heavy chain pulls taut below."],
    ["조류를 막던 석판을 밀어 내자 검은 물살이 역류하며 신전 기둥들이 흔들립니다.", "Moving the slab that blocked the current sends black water upstream and shakes the temple pillars."],
  ],
  DUN_UP_UNDERWATER: [
    ["심해 산호 왕관을 제단에서 들어 올리자 성채 밖 어둠 속에 거대한 눈이 뜹니다.", "Lifting the deep-coral crown from its altar opens an enormous eye in the darkness beyond the citadel."],
    ["전류를 흘리던 봉인 산호를 부수자 바닷물이 낮게 진동하고 성벽이 안쪽으로 휘어집니다.", "Breaking the seal coral that carried the current makes the sea hum and bends the walls inward."],
  ],
  DUN_TOP_UNDERWATER: [
    ["해구를 가로지른 닻사슬을 끊자 끝을 알 수 없는 아래에서 거대한 몸이 방향을 틉니다.", "Severing the anchor chain across the trench makes a colossal body turn in the lightless depths."],
    ["레비아탄의 비늘로 만든 봉인판을 뒤집자 수압이 급변하고, 해구 전체가 한 번 고동칩니다.", "Turning the leviathan-scale seal plate reverses the pressure and makes the whole trench pulse once."],
  ],
};

const gradeOrder = ["LOW", "MID", "UP", "TOP"];
const themeOrder = ["FOREST", "LAVA", "SNOW", "RUINS", "UNDERWATER"];
const dungeons = table("DungeonCatalogData").rows.sort((a, b) => {
  const [, aGrade, aTheme] = a.dungeonId.split("_");
  const [, bGrade, bTheme] = b.dungeonId.split("_");
  return gradeOrder.indexOf(aGrade) - gradeOrder.indexOf(bGrade)
    || themeOrder.indexOf(aTheme) - themeOrder.indexOf(bTheme);
});
const eventTable = table("EventData");
const baseEvents = eventTable.rows.filter((row) => !row.eventId.startsWith("evt_hidden_seal_"));
const triggerEvents = [];
const triggerChoices = [];
const localeRows = [];
const localeKeys = new Set(["event.hidden_seal.trigger", "event.choice.hidden_seal.observe"]);
localeRows.push({ Key: "event.hidden_seal.trigger", Source: "HIDDEN_BOSS_EVENT", Note: "Shared hidden boss seal trigger title", ko: "봉인의 전조", en: "Omen of the Broken Seal" });
localeRows.push({ Key: "event.choice.hidden_seal.observe", Source: "HIDDEN_BOSS_EVENT", Note: "Shared hidden boss seal event choice", ko: "징조를 살핀다", en: "Study the omen" });

for (const dungeon of dungeons) {
  const copy = messages[dungeon.dungeonId];
  if (!copy) throw new Error(`missing hidden boss copy for ${dungeon.dungeonId}`);
  for (const [index, triggerId] of ["A", "B"].entries()) {
    const eventId = `evt_hidden_seal_${dungeon.dungeonId.toLowerCase()}_${triggerId.toLowerCase()}`;
    const notificationLocaleKey = `event.hidden_seal.${dungeon.dungeonId.toLowerCase()}.${triggerId.toLowerCase()}`;
    triggerEvents.push({ eventId, displayName: "봉인의 전조", poolKind: "THEME", themeId: dungeon.themeId,
      // weight matches the shipped EventData.csv (1). The builder previously hardcoded 3, so running
      // it retuned how often the hidden-seal omen appears in all 40 trigger events - a balance change
      // nobody asked for. The shipped table is the contract; keep the builder faithful to it.
      weight: "1", localeKey: "event.hidden_seal.trigger", hiddenBossTriggerId: triggerId, notificationLocaleKey,
      promptLocaleKey: "" });
    triggerChoices.push({ choiceId: `${eventId}__observe`, eventId, actionId: "observe", displayName: "징조를 살핀다",
      sortOrder: "1", nature: "NEUTRAL", stat: "", basis: "", aggregation: "NONE", difficulty: "NONE",
      majorFailEnabled: "false", costJson: "[]", successJson: "[]", failureJson: "[]", majorFailureJson: "[]",
      localeKey: "event.choice.hidden_seal.observe" });
    localeKeys.add(notificationLocaleKey);
    localeRows.push({ Key: notificationLocaleKey, Source: `HIDDEN_BOSS_${dungeon.dungeonId}_${triggerId}`,
      Note: `One-shot hidden boss seal trigger ${triggerId}`, ko: copy[index][0], en: copy[index][1] });
  }
}

// promptLocaleKey is authored in EventData.csv and this builder does not own it, but the header list
// below is what gets written - omitting the column silently deleted it from all 65 base events. The
// base rows are spread from the shipped CSV so the value is already present; trigger events supply an
// empty one.
write("EventData", ["eventId", "displayName", "poolKind", "themeId", "weight", "localeKey", "hiddenBossTriggerId", "notificationLocaleKey", "promptLocaleKey"],
  [...baseEvents.map((row) => ({ ...row, hiddenBossTriggerId: "", notificationLocaleKey: "" })), ...triggerEvents]);

const choiceTable = table("EventChoiceData");
write("EventChoiceData", choiceTable.headers,
  [...choiceTable.rows.filter((row) => !row.eventId.startsWith("evt_hidden_seal_")), ...triggerChoices]);

const commonIds = baseEvents.filter((row) => row.poolKind === "COMMON").map((row) => row.eventId);
const baseThemeIds = new Map();
for (const dungeon of dungeons) {
  if (!baseThemeIds.has(dungeon.themeId)) {
    baseThemeIds.set(dungeon.themeId, baseEvents.filter((row) => row.poolKind === "THEME" && row.themeId === dungeon.themeId).map((row) => row.eventId));
  }
}
const eventPools = [];
for (const dungeon of dungeons) {
  const poolId = `event_pool_${dungeon.dungeonId.toLowerCase()}`;
  for (const eventId of commonIds) eventPools.push({ poolId, dungeonId: dungeon.dungeonId, themeId: dungeon.themeId, scope: "COMMON", scopeWeight: "60", eventId });
  const triggerIds = triggerEvents.filter((row) => row.eventId.includes(dungeon.dungeonId.toLowerCase())).map((row) => row.eventId);
  for (const eventId of [...baseThemeIds.get(dungeon.themeId), ...triggerIds]) eventPools.push({ poolId, dungeonId: dungeon.dungeonId, themeId: dungeon.themeId, scope: "THEME", scopeWeight: "40", eventId });
}
write("EventPoolData", ["poolId", "dungeonId", "themeId", "scope", "scopeWeight", "eventId"], eventPools);

// The hidden boss is chosen per THEME and is deliberately independent of dungeon grade: all four
// dungeons of a theme summon the same hidden boss, and the grade only decides how hard it is and how
// much of its drop table is exposed. Each theme's canonical pick is the highest-grade boss authored
// for that theme, so the HIGHEST dungeon fights it at its raw MonsterFullData stats and lower grades
// apply debuffs on top. This replaces the previous rule, which took whichever monster happened to
// carry monsterRole=BOSS in that dungeon's DungeonMonsterPoolData row - that conflated "this
// dungeon's ordinary boss encounter" with "this theme's hidden boss".
const CANONICAL_HIDDEN_BOSS = {
  FOREST: { monsterId: "boss_mix_golem", mobility: "4" },
  RUINS: { monsterId: "boss_papulatus", mobility: "6" },
  SNOW: { monsterId: "boss_zakum", mobility: "4" },
  LAVA: { monsterId: "boss_crimson_balrog", mobility: "6" },
  UNDERWATER: { monsterId: "boss_horntail", mobility: "4" },
};
const monsterPools = table("DungeonMonsterPoolData").rows;
const hiddenPools = dungeons.map((dungeon) => {
  const canonical = CANONICAL_HIDDEN_BOSS[dungeon.themeId];
  if (!canonical) throw new Error(`[hidden-boss] no canonical hidden boss for theme ${dungeon.themeId}`);
  return { dungeonId: dungeon.dungeonId, monsterId: canonical.monsterId, weight: "15", mobility: canonical.mobility };
});
write("DungeonHiddenBossPoolData", ["dungeonId", "monsterId", "weight", "mobility"], hiddenPools);

const monsters = table("MonsterFullData").rows;
// Skill-stone drops are curated per monster (a specific skill per boss, different for BASE and
// HIDDEN) and this builder never authored them, yet it rewrites the whole MonsterDropData file. Left
// as-is it silently deleted every SKILL_STONE row - 51 of the 152 shipped rows - and broke the
// audit's "every monster needs a BASE skill stone" contract. Carry them through untouched instead of
// trying to re-derive an assignment that is not reproducible from a rule.
// minGradeOrder gates an entry behind the dungeon's gradeOrder (LOWER..HIGHEST = 1..4): the row only
// drops in dungeons of that grade or higher. A hidden boss is the same monster in all four grades, so
// this is what makes the HIGHEST dungeon worth clearing - it exposes the whole four-entry hidden table
// while LOWER exposes one. BASE rows stay at 1 because ordinary drops are never grade-gated.
const preservedProgressionDrops = table("MonsterDropData").rows
  .filter((row) => row.itemKind === "SKILL_STONE" || row.itemKind === "CONSUMABLE")
  .map((row) => ({ ...row, minGradeOrder: row.dropContext === "HIDDEN" ? "3" : "1" }));
const roleChance = { NORMAL: 3500, ELITE: 6500, BOSS: 10000 };
const roleQuantity = { NORMAL: [1, 1], ELITE: [1, 2], BOSS: [2, 3] };
const monsterDrops = monsters.map((monster) => ({
  monsterId: monster.monsterId, dropContext: "BASE", entryId: "theme_material",
  itemTemplateId: `MAT_${monster.themeId}_ESSENCE`, itemKind: "MATERIAL",
  chanceBp: roleChance[monster.monsterKind] || 3500,
  minQuantity: (roleQuantity[monster.monsterKind] || [1, 1])[0], maxQuantity: (roleQuantity[monster.monsterKind] || [1, 1])[1],
  minGradeOrder: "1",
}));
// The awakened skill stone is the top prize of the hidden table and is exposed only in HIGHEST
// dungeons (minGradeOrder 4). It references an already-canonical enabled SLOT skill, so no new skill
// is invented here - only a new drop entry. entryId differs from the curated "skill_stone" row
// because MonsterDropData is keyed by monsterId+dropContext+entryId.
const AWAKENED_SKILL_STONE_BY_THEME = {
  FOREST: "skill_master_explorer",
  RUINS: "skill_pathfinder_insight",
  SNOW: "skill_ice_lance",
  LAVA: "skill_meteor_fragment",
  UNDERWATER: "skill_guardian_challenge",
};
for (const monsterId of [...new Set(hiddenPools.map((row) => row.monsterId))]) {
  const monster = monsters.find((row) => row.monsterId === monsterId);
  const awakenedSkillId = AWAKENED_SKILL_STONE_BY_THEME[monster.themeId];
  if (!awakenedSkillId) throw new Error(`[hidden-boss] no awakened skill stone for theme ${monster.themeId}`);
  monsterDrops.push({ monsterId, dropContext: "HIDDEN", entryId: "awakened_essence",
    itemTemplateId: `MAT_${monster.themeId}_ESSENCE`, itemKind: "MATERIAL", chanceBp: 10000, minQuantity: 3, maxQuantity: 5,
    minGradeOrder: "1" });
  monsterDrops.push({ monsterId, dropContext: "HIDDEN", entryId: "seal_fragment",
    itemTemplateId: "MAT_HIDDEN_SEAL_FRAGMENT", itemKind: "MATERIAL", chanceBp: 2500, minQuantity: 1, maxQuantity: 1,
    minGradeOrder: "2" });
  monsterDrops.push({ monsterId, dropContext: "HIDDEN", entryId: "awakened_skill_stone",
    itemTemplateId: `skill_stone.${awakenedSkillId}`, itemKind: "SKILL_STONE", chanceBp: 10000, minQuantity: 1, maxQuantity: 1,
    minGradeOrder: "4" });
}
monsterDrops.push(...preservedProgressionDrops);
write("MonsterDropData", ["monsterId", "dropContext", "entryId", "itemTemplateId", "itemKind", "chanceBp", "minQuantity", "maxQuantity", "minGradeOrder"], monsterDrops);

const localeTable = table("LocaleAdventureData");
const keptLocale = localeTable.rows.filter((row) => row.Key !== "event.hidden_seal.trigger"
  && row.Key !== "event.choice.hidden_seal.observe" && !row.Key.startsWith("event.hidden_seal.dun_"));
write("LocaleAdventureData", localeTable.headers, [...keptLocale, ...localeRows].sort((a, b) => a.Key.localeCompare(b.Key)));

const contractTable = table("ContentLocaleKeys");
const keptContract = contractTable.rows.filter((row) => row.localeKey !== "event.hidden_seal.trigger"
  && row.localeKey !== "event.choice.hidden_seal.observe" && !row.localeKey.startsWith("event.hidden_seal.dun_"));
write("ContentLocaleKeys", contractTable.headers,
  [...keptContract, ...[...localeKeys].map((localeKey) => ({ localeKey }))].sort((a, b) => a.localeKey.localeCompare(b.localeKey)));

const manifestTable = table("DataSetManifestData");
const manifestRows = manifestTable.rows.filter((row) => row.dataSetName !== "DungeonHiddenBossPoolData" && row.dataSetName !== "MonsterDropData");
manifestRows.push({ dataSetName: "DungeonHiddenBossPoolData", category: "CONTENT", primaryKey: "dungeonId,monsterId",
  minRows: String(hiddenPools.length), cardinalityMode: "MINIMUM", maintainerNote: "Dungeon-specific weighted hidden boss candidates" });
manifestRows.push({ dataSetName: "MonsterDropData", category: "CONTENT", primaryKey: "monsterId,dropContext,entryId",
  minRows: String(monsterDrops.length), cardinalityMode: "MINIMUM", maintainerNote: "Per-monster BASE and hidden-tier item drop entries; monster EXP is intentionally absent" });
const actualCounts = {
  DataSetManifestData: manifestRows.length,
  EventData: baseEvents.length + triggerEvents.length,
  EventChoiceData: choiceTable.rows.filter((row) => !row.eventId.startsWith("evt_hidden_seal_")).length + triggerChoices.length,
  EventPoolData: eventPools.length,
  DungeonHiddenBossPoolData: hiddenPools.length,
  DungeonMonsterPoolData: monsterPools.length,
  MonsterDropData: monsterDrops.length,
  LocaleAdventureData: keptLocale.length + localeRows.length,
  ContentLocaleKeys: keptContract.length + localeKeys.size,
};
for (const row of manifestRows) if (actualCounts[row.dataSetName] !== undefined) row.minRows = String(actualCounts[row.dataSetName]);
write("DataSetManifestData", manifestTable.headers, manifestRows);

console.log(`HIDDEN_BOSS_DATA_OK dungeons=${dungeons.length} triggers=${triggerEvents.length} eventPools=${eventPools.length} hiddenPools=${hiddenPools.length} monsterDrops=${monsterDrops.length}`);
