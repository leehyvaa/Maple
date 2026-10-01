"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { stripMluaForScan, collectMethodBlocks } = require("./lib/audit_mlua_extract.cjs");

const ROOT = process.env.MSW_AUDIT_ROOT
  ? path.resolve(process.env.MSW_AUDIT_ROOT)
  : path.resolve(__dirname, "../..");
const DATA_DIR = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const failures = [];

const AVATAR_VISUAL_HEADERS = [
  "templateId", "bodyRuid", "hairRuid", "faceRuid", "coatRuid", "pantsRuid", "longcoatRuid", "shoesRuid",
];

const EQUIPMENT_HEADERS = [
  "templateId", "legacyAlias", "avatarItemRuid", "avatarSlot", "iconImageRuid", "rendererContract", "equipmentLevel",
];

function readCsv(filePath) {
  const text = fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, "");
  const lines = text.split(/\r?\n/).filter((line) => line.length > 0);
  const headers = lines[0].split(",");
  const rows = lines.slice(1).map((line) => {
    const cells = line.split(",");
    const row = {};
    headers.forEach((header, index) => {
      row[header] = cells[index] ?? "";
    });
    return row;
  });
  return { headers, rows };
}

function methodBody(text, methodName) {
  const blocks = collectMethodBlocks(text);
  const block = blocks.find((entry) => entry.name === methodName);
  if (!block) return null;
  return text.split(/\r?\n/).slice(block.bodyStart, block.end + 1).join("\n");
}

function fail(message) {
  failures.push(message);
}

function playBasicContractOk(body) {
  return body != null
    && /PlayBodyActionState\s*\(\s*avatarEntity\s*,[\s\S]*MapleAvatarBodyActionState\.Attack/.test(body)
    && /projectileKind\s*===?\s*"ARROW"/.test(body)
    && /PlayCustomAction\s*\(\s*avatarEntity\s*,\s*"shoot1"\s*,\s*"shoot1"\s*,\s*SpriteAnimClipPlayType\.Onetime/.test(body)
    && !/ActionStateChangedEvent|attackMotionProfile|attackOrdinal|swingO|swingT|stabO|stabT/.test(body);
}

function auditMotionPresenter() {
  const filePath = path.join(ROOT, "RootDesk/MyDesk/Shared/Presentation/AvatarMotionPresenterLogic.mlua");
  const text = fs.readFileSync(filePath, "utf8");
  const stripped = stripMluaForScan(text);
  const playBody = methodBody(stripped, "PlayBodyActionState");
  if (!playBody) {
    fail("PlayBodyActionState missing");
    return;
  }
  if (!/ResolveAvatarRoot/.test(playBody) || !/BodyActionStateChangeEvent/.test(playBody)
    || !/root:SendEvent/.test(playBody)) {
    fail("PlayBodyActionState must send BodyActionStateChangeEvent to root");
  }
  if (/ResolveBodyEntity/.test(playBody) || /body:SendEvent/.test(playBody)) {
    fail("PlayBodyActionState must not target body");
  }
  const playCustom = methodBody(stripped, "PlayCustomAction");
  if (!playCustom) {
    fail("PlayCustomAction missing");
    return;
  }
  if (!/ResolveBodyEntity/.test(playCustom) || !/ActionStateChangedEvent/.test(playCustom)
    || !/body:SendEvent/.test(playCustom)) {
    fail("PlayCustomAction must send ActionStateChangedEvent to body");
  }
  if (/BodyActionStateChangeEvent/.test(playCustom) || /ResolveAvatarRoot/.test(playCustom)) {
    fail("PlayCustomAction must not send body-state events to root");
  }
  const playBasic = methodBody(text, "PlayBasicAttack");
  if (!playBasic) {
    fail("PlayBasicAttack missing");
  } else if (!playBasicContractOk(playBasic)) {
    fail("PlayBasicAttack must use shoot1 for ARROW and native Attack for other weapons");
  } else if (playBasicContractOk(playBasic.replace("MapleAvatarBodyActionState.Attack", "MapleAvatarBodyActionState.Alert"))) {
    fail("audit mutation sentinel failed: native Attack state bypass");
  }
}

function auditCueSupport() {
  const filePath = path.join(ROOT, "RootDesk/MyDesk/Replay/Presentation/ExpeditionReplayCueSupportLogic.mlua");
  const text = fs.readFileSync(filePath, "utf8");
  const stripped = stripMluaForScan(text);
  if (/SCOUT.*shoot1|shoot1.*SCOUT|MAGE.*alert|alert.*MAGE/.test(stripped)) {
    fail("role-based attack fallback must not return");
  }
  if (/ResolveUnitAttackMotionProfile|attackMotionProfile|unitAttackMotionProfiles/.test(stripped)) {
    fail("replay basic attack must not carry manual weapon motion profiles");
  }

  // The replay actor/motion owner moved from ExpeditionReplayCueSupport into PlacementCombatPresenter.
  // Keep the original contract: native basic attacks, custom skill actions only, and locomotion restore
  // after the one-shot completes. Monster SFX remains in the cue support above.
  const effectsPath = path.join(ROOT, "RootDesk/MyDesk/Replay/Presentation/PlacementCombatEffectsPresenterLogic.mlua");
  const effectsText = fs.readFileSync(effectsPath, "utf8");
  const effects = stripMluaForScan(effectsText);
  // The branch discriminator is an authored string literal, so inspect this method on the raw source.
  // Using the stripped text here would erase "SKILL" and make the audit reject a valid branch.
  const requestMotion = methodBody(effectsText, "RequestMotion");
  const updateMotion = methodBody(effects, "UpdateMotion");
  if (!requestMotion || !/kind\s*==\s*"SKILL"[\s\S]*PlayManaSkill/.test(requestMotion)
    || !/elseif\s+record\.avatar[\s\S]*PlayBasicAttack/.test(requestMotion)
    || /record\.basicMotion[\s\S]*PlayCustomAction|PlayCustomAction[\s\S]*record\.basicMotion/.test(requestMotion)) {
    fail("placement replay basic attacks must use native PlayBasicAttack while skills keep their custom action path");
  }
  if (!updateMotion || !/RestoreLocomotion/.test(updateMotion)) {
    fail("placement replay must restore stand/walk locomotion after an attack action finishes");
  }
}

function auditReplayStateLifecycle() {
  const presenterPath = path.join(ROOT, "RootDesk/MyDesk/Replay/PlacementCombatPresenterLogic.mlua");
  const presenter = stripMluaForScan(fs.readFileSync(presenterPath, "utf8"));
  const spawn = methodBody(presenter, "Spawn");
  const stop = methodBody(presenter, "Stop");
  // Placement replay no longer keeps a second expedition replay-context/readiness map. Appearance is
  // applied to the actor at SPAWN, and Stop owns all actor/effect/timer state before clearing Units.
  if (!spawn || !/AvatarAppearanceUILogic:Apply\s*\(\s*entity\s*,\s*cue\.appearance/.test(spawn)) {
    fail("placement replay must apply the projected appearance when an avatar actor spawns");
  }
  if (!stop || !/ResetSkillEffect/.test(stop) || !/ReleasePassiveEffects/.test(stop)
    || !/ReleaseMotion/.test(stop) || !/self\.Units\s*=\s*\{\}/.test(stop)) {
    fail("placement replay release must clear actor motion/effects and discard cached unit state");
  }
  if (presenter.includes("attackMotionProfile") || presenter.includes("unitAttackMotionProfiles")) {
    fail("placement replay must not retain manual attack profile state");
  }
}

function auditLegacyFacades() {
  const rootDesk = path.join(ROOT, "RootDesk/MyDesk");
  const stack = [rootDesk];
  while (stack.length > 0) {
    const current = stack.pop();
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) {
        stack.push(full);
        continue;
      }
      if (!entry.name.endsWith(".mlua")) continue;
      const text = fs.readFileSync(full, "utf8");
      const stripped = stripMluaForScan(text);
      if (/method\s+\w+\s+PlayAvatarAction\s*\(/.test(stripped)
        || /:PlayAvatarAction\s*\(/.test(stripped)) {
        fail(`${path.relative(ROOT, full).replace(/\\/g, "/")}: PlayAvatarAction must be removed`);
      }
      if (/attackMotionProfile|AvatarAttackActionResolverLogic/.test(stripped)) {
        fail(`${path.relative(ROOT, full).replace(/\\/g, "/")}: manual basic-attack weapon mapping must be removed`);
      }
    }
  }
}

function auditResolverRemoved() {
  const filePath = path.join(ROOT, "RootDesk/MyDesk/Shared/Presentation/AvatarAttackActionResolverLogic.mlua");
  if (fs.existsSync(filePath)) {
    fail("AvatarAttackActionResolverLogic must stay removed; MSW owns weapon-to-basic-attack mapping");
  }
}

function auditEquipmentData() {
  const equipment = readCsv(path.join(DATA_DIR, "EquipmentVisualData.csv"));
  if (equipment.headers.join(",") !== EQUIPMENT_HEADERS.join(",")) {
    fail(`EquipmentVisualData headers drift: ${equipment.headers.join(",")}`);
  }
  const weaponRuids = new Set();
  let weaponCount = 0;
  for (const row of equipment.rows) {
    const isWeapon = row.avatarSlot === "ONE_HANDED_WEAPON" || row.avatarSlot === "TWO_HANDED_WEAPON";
    if (isWeapon) {
      weaponCount += 1;
      if (row.rendererContract !== "EQUIP_AND_ICON") {
        fail(`weapon ${row.templateId}: rendererContract must be EQUIP_AND_ICON`);
      }
      if (!/^[0-9a-f]{32}$/.test(row.avatarItemRuid || "")) {
        fail(`weapon ${row.templateId}: avatarItemRuid invalid`);
      }
      if (row.iconImageRuid !== `thumbnail://${row.avatarItemRuid}`) {
        fail(`weapon ${row.templateId}: icon must thumbnail avatarItemRuid`);
      }
      if (weaponRuids.has(row.avatarItemRuid)) {
        fail(`weapon ${row.templateId}: duplicate avatarItemRuid`);
      }
      weaponRuids.add(row.avatarItemRuid);
    }
  }
  if (weaponCount !== 50) {
    fail(`expected 30 launch and 20 compatibility weapons, found ${weaponCount}`);
  }
  return { weaponCount };
}

function auditAvatarVisualHeaders() {
  const avatar = readCsv(path.join(DATA_DIR, "AvatarVisualData.csv"));
  if (avatar.headers.join(",") !== AVATAR_VISUAL_HEADERS.join(",")) {
    fail(`AvatarVisualData headers drift: ${avatar.headers.join(",")}`);
  }
}

const stats = { weaponCount: 0 };
try {
  auditMotionPresenter();
  auditCueSupport();
  auditReplayStateLifecycle();
  auditLegacyFacades();
  auditResolverRemoved();
  Object.assign(stats, auditEquipmentData());
  auditAvatarVisualHeaders();
} catch (error) {
  fail(error.message);
}

const result = {
  ok: failures.length === 0,
  failures,
  weaponCount: stats.weaponCount,
};
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
