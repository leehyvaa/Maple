const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const dataDir = path.join(root, "RootDesk/MyDesk/Data/M2");
const parseCsvLine = (line) => {
  const values = [];
  let value = "";
  let quoted = false;
  for (let index = 0; index < line.length; index += 1) {
    const char = line[index];
    if (quoted) {
      if (char === '"' && line[index + 1] === '"') { value += '"'; index += 1; }
      else if (char === '"') quoted = false;
      else value += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") { values.push(value); value = ""; }
    else value += char;
  }
  values.push(value);
  return values;
};
const readCsv = (name) => {
  const lines = fs.readFileSync(path.join(dataDir, name), "utf8").replace(/^\uFEFF/, "").trim().split(/\r?\n/);
  const headers = parseCsvLine(lines.shift());
  return lines.map(line => Object.fromEntries(parseCsvLine(line).map((v, i) => [headers[i], v])));
};
const titleFromIdentifier = (value) => String(value).replace(/^(mon|boss|evt)_/, "").replaceAll("_", " ").replace(/\b\w/g, letter => letter.toUpperCase());
const csvCell = (value) => {
  const text = String(value ?? "");
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
};
const writeCsv = (name, headers, rows) => {
  const body = [headers, ...rows].map(row => row.map(csvCell).join(",")).join("\n") + "\n";
  fs.writeFileSync(path.join(dataDir, name), body, "utf8");
};
const writeMeta = (name, id, contentType, serverOnly) => {
  const meta = {
    Id: "", GameId: "", EntryKey: `${contentType}://${id}`,
    ContentType: `x-mod/${contentType}`, Content: "", Usage: 0,
    UsePublish: 1, UseService: contentType === "userdataset" && serverOnly ? 1 : 0,
    CoreVersion: "26.5.0.0", StudioVersion: "0.1.0.0", DynamicLoading: 0,
    ContentProto: { Use: "Json", Json: {
      name, id, serveronly: serverOnly, syncDataSetWebUrl: "", iswebsync: false, dynamicloading: 0,
    } },
  };
  if (contentType === "localedataset") delete meta.ContentProto.Json.dynamicloading;
  else delete meta.ContentProto.Json.iswebsync;
  const preserveNoNewline = name === "M2LocaleData" || name === "M2MonsterVisualData";
  const encoded = preserveNoNewline ? JSON.stringify(meta, null, 2).replaceAll("\n", "\r\n") : `${JSON.stringify(meta, null, 2)}\n`;
  fs.writeFileSync(path.join(dataDir, `${name}.${contentType}`), encoded, "utf8");
};

const skills = readCsv("M2SkillData.csv");
const equipment = readCsv("M2EquipmentData.csv");
const monsters = readCsv("M2MonsterFullData.csv");
const events = readCsv("M2EventData.csv");
const choices = readCsv("M2EventChoiceData.csv");

const effectKo = { SHIELD: "수호", HEAL: "회복", BUFF: "격려", DAMAGE: "강타", STATUS: "봉인", SUMMON: "소환" };
const effectEn = { SHIELD: "Guard", HEAL: "Mend", BUFF: "Rally", DAMAGE: "Strike", STATUS: "Seal", SUMMON: "Summon" };
const uniqueKo = ["철벽의 맹세", "숲의 동행자", "별빛 파열", "속박의 문장", "정령 부름", "용맹한 일격", "시간 봉인", "수호수 소환", "낙뢰 집중", "침묵의 룬", "불꽃 정령", "대지 분쇄", "빙결 인장", "바람 정령", "월광 폭발", "중력 속박", "고대 소환", "원정대의 결의"];
const uniqueEn = ["Ironwall Oath", "Forest Companion", "Starlight Burst", "Binding Sigil", "Spirit Call", "Valiant Blow", "Time Seal", "Guardian Summon", "Lightning Focus", "Rune of Silence", "Flame Spirit", "Earth Breaker", "Frost Sigil", "Wind Spirit", "Moonlight Burst", "Gravity Bind", "Ancient Summon", "Expedition Resolve"];
const monsterKo = ["초록 슬라임", "꽃잎 슬라임", "이끼 달팽이", "숲 주황버섯", "뿔버섯", "씨앗 사수", "덩굴 멧돼지", "고목 수호자", "독버섯", "안개 슬라임", "숲 도깨비", "가시 사수", "돌껍질 거북", "수풀 늑대", "맹독 달팽이", "고대 나무정령", "밤이슬 슬라임", "바람 사수", "붉은 멧돼지", "숲의 골렘", "암흑버섯", "가시 늑대", "돌진 골렘", "타락한 수호자", "환영 슬라임", "포자 마술사", "뿌리 파수꾼", "폭주 멧돼지", "독안개 정령", "고목 사수", "숲의 심판자", "하급 숲의 발록"];
const monsterEn = monsterKo.map((_, i) => `Lower Forest Monster ${String(i + 1).padStart(2, "0")}`);
const eventKo = ["낡은 제단", "안전한 샘터", "잊힌 일지", "버려진 보급함", "수상한 발자국", "갈림길의 표지", "숲지기의 부탁", "약초 군락", "무너진 다리", "귀환 포탈", "별빛 이야기", "숨겨진 광맥", "독안개 지대", "고대 관문", "떠돌이 탐험가", "비밀 창고", "발록의 흔적", "뒤틀린 포탈"];
const eventEn = ["Weathered Altar", "Safe Spring", "Forgotten Journal", "Abandoned Supplies", "Suspicious Tracks", "Forked Signpost", "Keeper's Request", "Herb Colony", "Collapsed Bridge", "Return Portal", "Starlit Tale", "Hidden Vein", "Poison Mist", "Ancient Gate", "Wandering Explorer", "Secret Storehouse", "Balrog's Trace", "Twisted Portal"];

const localeRows = [];
for (const row of skills) {
  const n = Number(row.skillId.slice(-2));
  const unique = row.skillClass === "UNIQUE";
  localeRows.push([row.localeKey, row.skillId, unique ? "Unique skill" : "Slot skill",
    unique ? uniqueKo[n - 1] : `${effectKo[row.effectKind]} 전술 ${String(n).padStart(2, "0")}`,
    unique ? uniqueEn[n - 1] : `${effectEn[row.effectKind]} Tactic ${String(n).padStart(2, "0")}`]);
}
for (const row of equipment) {
  const n = Number(row.equipmentId.slice(-2));
  const kindKo = row.slotKind === "WEAPON" ? "원정 무기" : row.slotKind === "ARMOR" ? "원정 방어구" : "원정 장신구";
  const kindEn = row.slotKind === "WEAPON" ? "Expedition Weapon" : row.slotKind === "ARMOR" ? "Expedition Armor" : "Expedition Accessory";
  localeRows.push([row.localeKey, row.equipmentId, `${row.slotKind} tier ${row.tier}`, `${kindKo} ${String(n).padStart(2, "0")}`, `${kindEn} ${String(n).padStart(2, "0")}`]);
}
for (const row of monsters) {
  localeRows.push([row.localeKey, row.monsterId, `${row.monsterKind} ${row.themeId} monster`, row.displayName, titleFromIdentifier(row.monsterId)]);
}
for (const row of events) {
  localeRows.push([row.localeKey, row.eventId, `${row.poolKind} event`, row.displayName, titleFromIdentifier(row.eventId)]);
}
for (const row of choices) {
  localeRows.push([row.localeKey, row.choiceId, `${row.nature} choice`, row.displayName, titleFromIdentifier(row.actionId)]);
}
writeCsv("M2LocaleData.csv", ["Key", "Source", "Note", "ko", "en"], localeRows);
writeMeta("M2LocaleData", "e59b72a2-ac27-4446-91fe-49ea0ae704e3", "localedataset", false);

const R = {
  guardianFx: "3c24dba83be3485b9f42f4d1bb55c8f1", scoutFx: "82aa3c1c6fe349f6a91377f4ca40522f", mageFx: "7d8a1679d4ae4dc28f1ff9e68a78798a",
  arrow: "81c583edfd514e0d9aa255b20c429097", magic: "12c5cb58874f42d6b21493e874b2747d",
  stand: "50faf654ee5d479cb2958edce9feaef0", move: "dc932872543f4a02bf41e977ab79e5ad", hit: "61c27025a8f14c478f30ede1b49758bc", die: "31ecb6c7cbc24599881f00cb01599f09",
};
const fxByKind = { SHIELD: R.guardianFx, HEAL: R.mageFx, BUFF: R.guardianFx, DAMAGE: R.scoutFx, STATUS: R.mageFx, SUMMON: R.mageFx };
const skillVisualRows = skills.map(row => {
  const ranged = row.effectKind === "HEAL" || row.effectKind === "BUFF" || row.effectKind === "STATUS" || row.effectKind === "SUMMON";
  const action = ranged ? (row.effectKind === "HEAL" ? "heal" : "shoot1") : (row.skillClass === "UNIQUE" ? "swingT1" : "swingO1");
  return [row.skillId, "ATTACK", "attack", action, fxByKind[row.effectKind], ranged ? R.magic : R.arrow, "PLAIN_RUID"];
});
writeCsv("M2SkillVisualData.csv", ["skillId", "stateKey", "bodyActionStateName", "coreActionCandidate", "effectRuid", "projectileRuid", "rendererContract"], skillVisualRows);
writeMeta("M2SkillVisualData", "ba198d6e-7dc6-4176-80dc-c06d86683201", "userdataset", true);

const monsterVisualRows = monsters.map(row => [row.monsterId, R.stand, R.move, R.hit, R.die, "LEFT", "ANIMATIONCLIP_DIRECT"]);
writeCsv("M2MonsterVisualData.csv", ["monsterId", "standRuid", "moveRuid", "hitRuid", "dieRuid", "authoredFacing", "rendererContract"], monsterVisualRows);
writeMeta("M2MonsterVisualData", "1f4b732d-c1f3-43ac-9597-1431818462df", "userdataset", false);

const avatars = [
  ["CHAR_GUARDIAN", "3cf4cb29ae344577b9eed37e531688a4", "0cc2f40189c541e386db182b4cb81350", "081392f20552422eabfa0b1f932e329c", "ccdf63054b0c4497a41cec2f9dcf6fe8", "c7d62b453c3a429cbfb7214b6d93cf15", "", "8a67bb2ad02044f09b014e21b2949283", "a40025ecab024ecfbb61bdc3490ace7d", "", "swingO1"],
  ["CHAR_SCOUT", "3cf4cb29ae344577b9eed37e531688a4", "56a38384231746d3b2c06e4cbba7756c", "8dc3e76d51d449b28a4953a2162aac74", "7c32c34f75bd4272b1fe4645c1cf5292", "60cd69af40d34427b25023b6b283fb57", "", "d17c62c7a81b43abaad097f53da9091d", "", "b38cb173f5554259aeafaeb9f7afd948", "shoot1"],
  ["CHAR_MAGE", "3cf4cb29ae344577b9eed37e531688a4", "90bddaded5c049d5a531ce388c3613ca", "b19ecdf523b74f3ba79887e2899dbe22", "", "", "e571cf6d0fe34b14a3626e1dfcc340c1", "8d90bfb6fcb44494b7053bb313911f21", "", "6f25cf0054ad48bfa700fc5aa7648968", "swingT1"],
];
writeCsv("M2AvatarVisualData.csv", ["templateId", "bodyRuid", "hairRuid", "faceRuid", "coatRuid", "pantsRuid", "longcoatRuid", "shoesRuid", "oneHandWeaponRuid", "twoHandWeaponRuid", "attackCoreAction"], avatars);
writeMeta("M2AvatarVisualData", "8b3b475a-4183-49c6-b19a-6e97035a80bd", "userdataset", true);

const weaponRuids = [avatars[0][8], avatars[1][9], avatars[2][9]];
const armorRuids = [avatars[0][4], avatars[1][4], avatars[2][6]];
const accessoryRuids = [avatars[0][7], avatars[1][7], avatars[2][7], avatars[0][2], avatars[1][2], avatars[2][2]];
const equipmentVisualRows = equipment.map((row, i) => {
  const pool = row.slotKind === "WEAPON" ? weaponRuids : row.slotKind === "ARMOR" ? armorRuids : accessoryRuids;
  const plain = pool[i % pool.length];
  return [row.equipmentId, plain, `thumbnail://${plain}`, row.slotKind === "WEAPON" || row.slotKind === "ARMOR" ? "EQUIP_AND_ICON" : "ICON_ONLY"];
});
writeCsv("M2EquipmentVisualData.csv", ["equipmentId", "avatarItemRuid", "iconImageRuid", "rendererContract"], equipmentVisualRows);
writeMeta("M2EquipmentVisualData", "f6956ea1-8e66-4e0f-a3b0-0fd34fc59a64", "userdataset", true);

console.log(JSON.stringify({ locale: localeRows.length, skills: skillVisualRows.length, monsters: monsterVisualRows.length, avatars: avatars.length, equipment: equipmentVisualRows.length }));
