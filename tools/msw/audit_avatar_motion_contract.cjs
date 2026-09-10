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
  "templateId", "legacyAlias", "avatarItemRuid", "avatarSlot", "iconImageRuid", "rendererContract",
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
    && !/PlayCustomAction|ActionStateChangedEvent|attackMotionProfile|attackOrdinal|swingO|swingT|stabO|stabT|shoot1/.test(body);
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
  const playBasic = methodBody(stripped, "PlayBasicAttack");
  if (!playBasic) {
    fail("PlayBasicAttack missing");
  } else if (!playBasicContractOk(playBasic)) {
    fail("PlayBasicAttack must delegate to MapleAvatarBodyActionState.Attack without a manual weapon profile");
  } else if (playBasicContractOk(playBasic.replace("MapleAvatarBodyActionState.Attack", "MapleAvatarBodyActionState.Alert"))) {
    fail("audit mutation sentinel failed: native Attack state bypass");
  }
}

function auditCueSupport() {
  const filePath = path.join(ROOT, "RootDesk/MyDesk/Replay/Presentation/ExpeditionReplayCueSupportLogic.mlua");
  const text = fs.readFileSync(filePath, "utf8");
  const stripped = stripMluaForScan(text);
  if (!/PlayAvatarBasicAttack/.test(stripped)) {
    fail("ExpeditionReplayCueSupportLogic must call PlayAvatarBasicAttack");
  }
  if (/SCOUT.*shoot1|shoot1.*SCOUT|MAGE.*alert|alert.*MAGE/.test(stripped)) {
    fail("role-based attack fallback must not return");
  }
  if (/ResolveUnitAttackMotionProfile|attackMotionProfile|unitAttackMotionProfiles/.test(stripped)) {
    fail("replay basic attack must not carry manual weapon motion profiles");
  }
  const playAttack = methodBody(stripped, "SupportPlayUnitAttackAction");
  // Appearance readiness used to be a bare `context.unitAppearanceReady` map; it is now one field on
  // the per-unit record owned by ExpeditionReplayUnitStateLogic, read through IsAppearanceReady.
  // The contract is unchanged: playback must not start before the costume Apply finished.
  if (!playAttack
    || !/IsAppearanceReady/.test(playAttack)
    || !/PlayAvatarBasicAttack/.test(playAttack)
    || !/PlayAvatarCustomAction/.test(playAttack)
    || !/SetTimerOnce[\s\S]*PlayIdleMotion/.test(playAttack)) {
    fail("basic/custom attacks must share appearance-ready playback and post-play idle timing");
  }
  if (playAttack && /PlayIdleMotion[\s\S]*PlayAvatar(?:BasicAttack|CustomAction)/.test(playAttack)) {
    fail("idle return must be scheduled only after the avatar attack is played");
  }
}

function auditReplayStateLifecycle() {
  const supportPath = path.join(ROOT, "RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua");
  const support = stripMluaForScan(fs.readFileSync(supportPath, "utf8"));
  const buildContext = methodBody(support, "SupportBuildReplayContext");
  // The mutable half of the context moved to the view's RefreshReplayContextScalars so the schema has
  // one writer instead of two; the per-unit record map is still created on the support side. Both
  // halves are scanned because either one going missing breaks the same contract. Appearance readiness
  // lives on that record (`UnitRecords` here, `context.units` on the context) instead of its own map.
  const ensureTables = methodBody(support, "SupportEnsureReplayStateTables");
  const viewPath = path.join(ROOT, "RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua");
  const refreshScalars = methodBody(stripMluaForScan(fs.readFileSync(viewPath, "utf8")),
    "RefreshReplayContextScalars");
  if (!buildContext || /unitAttackMotionProfiles/.test(buildContext)
    || !ensureTables || !/UnitRecords/.test(ensureTables)
    || !refreshScalars || !/context\.units\s*=/.test(refreshScalars)) {
    fail("replay context must carry appearance readiness without attack profiles");
  }

  const releasePath = path.join(ROOT, "RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua");
  const releaseText = stripMluaForScan(fs.readFileSync(releasePath, "utf8"));
  const release = methodBody(releaseText, "ReleaseCombatPresentation");
  const clearAvatar = methodBody(releaseText, "ClearReplayAvatarState");
  // The facade and the cached context now share one record map, so a single ClearAppearanceReady call
  // covers what used to need two `= {}` assignments (one per copy of the readiness map).
  if (!release || !/ClearReplayAvatarState/.test(release)
    || !clearAvatar || !/ClearAppearanceReady/.test(clearAvatar)) {
    fail("replay release must clear facade and cached appearance readiness state");
  }
  if (clearAvatar && /AttackMotionProfile|attackMotionProfile/.test(clearAvatar)) {
    fail("replay release must not retain manual attack profile state");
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
  if (weaponCount !== 40) {
    fail(`expected 20 launch and 20 compatibility weapons, found ${weaponCount}`);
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
