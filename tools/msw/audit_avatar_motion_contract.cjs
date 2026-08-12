"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { stripMluaForScan, collectMethodBlocks } = require("./lib/audit_mlua_extract.cjs");

const ROOT = process.env.MSW_AUDIT_ROOT
  ? path.resolve(process.env.MSW_AUDIT_ROOT)
  : path.resolve(__dirname, "../..");
const DATA_DIR = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const failures = [];

const ALLOWED_PROFILES = new Set([
  "ONE_HAND_SLASH", "ONE_HAND_STAB", "ONE_HAND_BLUNT",
  "TWO_HAND_SLASH", "TWO_HAND_STAB", "TWO_HAND_BLUNT",
  "BOW", "MAGIC_ONE_HAND", "MAGIC_TWO_HAND",
]);

const AVATAR_VISUAL_HEADERS = [
  "templateId", "bodyRuid", "hairRuid", "faceRuid", "coatRuid", "pantsRuid", "longcoatRuid", "shoesRuid",
];

const EQUIPMENT_HEADERS = [
  "templateId", "legacyAlias", "avatarItemRuid", "avatarSlot", "attackMotionProfile",
  "iconImageRuid", "rendererContract",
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
    && /AvatarAttackActionResolverLogic:Resolve\s*\(\s*profile\s*,\s*attackOrdinal\s*\)/.test(body)
    && /PlayCustomAction\s*\(\s*avatarEntity\s*,\s*action\.coreAction\s*,\s*action\.partsAction/.test(body);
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
    fail("PlayBasicAttack must resolve the profile and forward the resolved custom action");
  } else if (playBasicContractOk(playBasic.replace("AvatarAttackActionResolverLogic:Resolve", "BrokenResolver:Resolve"))) {
    fail("audit mutation sentinel failed: PlayBasicAttack resolver bypass");
  }
}

function auditCueSupport() {
  const filePath = path.join(ROOT, "RootDesk/MyDesk/Replay/Presentation/ExpeditionReplayCueSupportLogic.mlua");
  const text = fs.readFileSync(filePath, "utf8");
  const stripped = stripMluaForScan(text);
  if (!/PlayAvatarBasicAttack/.test(stripped)) {
    fail("ExpeditionReplayCueSupportLogic must call PlayAvatarBasicAttack");
  }
  if (/MapleAvatarBodyActionState\.Attack/.test(stripped)) {
    fail("replay basic attack must not use MapleAvatarBodyActionState.Attack");
  }
  if (/SCOUT.*shoot1|shoot1.*SCOUT|MAGE.*alert|alert.*MAGE/.test(stripped)) {
    fail("role-based attack fallback must not return");
  }
  const resolveProfile = methodBody(text, "ResolveUnitAttackMotionProfile");
  if (!resolveProfile || !/UNARMED/.test(resolveProfile)) {
    fail("empty unit attack profiles must resolve to UNARMED");
  }
  const playAttack = methodBody(stripped, "SupportPlayUnitAttackAction");
  if (!playAttack
    || !/unitAppearanceReady/.test(playAttack)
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
  if (!buildContext || !/unitAttackMotionProfiles/.test(buildContext) || !/unitAppearanceReady/.test(buildContext)) {
    fail("replay context must carry attack profiles and appearance readiness");
  }

  const releasePath = path.join(ROOT, "RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua");
  const releaseText = stripMluaForScan(fs.readFileSync(releasePath, "utf8"));
  const release = methodBody(releaseText, "ReleaseCombatPresentation");
  const clearAvatar = methodBody(releaseText, "ClearReplayAvatarState");
  if (!release || !/ClearReplayAvatarState/.test(release)
    || !clearAvatar || !/UnitAttackMotionProfiles\s*=\s*\{\}/.test(clearAvatar)
    || !/UnitAppearanceReady\s*=\s*\{\}/.test(clearAvatar)
    || !/unitAttackMotionProfiles\s*=\s*\{\}/.test(clearAvatar)
    || !/unitAppearanceReady\s*=\s*\{\}/.test(clearAvatar)) {
    fail("replay release must clear facade and cached profile/readiness state");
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
    }
  }
}

function auditResolver() {
  const filePath = path.join(ROOT, "RootDesk/MyDesk/Shared/Presentation/AvatarAttackActionResolverLogic.mlua");
  const text = fs.readFileSync(filePath, "utf8");
  const stripped = stripMluaForScan(text);
  if (/_UtilLogic:Random|os\.time|math\.random/.test(stripped)) {
    fail("AvatarAttackActionResolverLogic must stay deterministic");
  }
  const candidates = methodBody(text, "GetCandidates");
  const resolve = methodBody(stripped, "Resolve");
  const expectedCandidatePatterns = [
    /profile\s*==\s*"ONE_HAND_SLASH"\s*or\s*profile\s*==\s*"ONE_HAND_BLUNT"[\s\S]*?return\s*\{\s*"swingO1",\s*"swingO2",\s*"swingO3"\s*\}/,
    /profile\s*==\s*"ONE_HAND_STAB"[\s\S]*?return\s*\{\s*"stabO1",\s*"stabO2"\s*\}/,
    /profile\s*==\s*"TWO_HAND_SLASH"\s*or\s*profile\s*==\s*"TWO_HAND_BLUNT"[\s\S]*?return\s*\{\s*"swingT1",\s*"swingT2",\s*"swingT3"\s*\}/,
    /profile\s*==\s*"TWO_HAND_STAB"[\s\S]*?return\s*\{\s*"stabT1",\s*"stabT2"\s*\}/,
    /profile\s*==\s*"BOW"[\s\S]*?return\s*\{\s*"shoot1"\s*\}/,
    /profile\s*==\s*"MAGIC_ONE_HAND"\s*or\s*profile\s*==\s*"MAGIC_TWO_HAND"[\s\S]*?return\s*\{\s*"swingO2",\s*"swingO1",\s*"swingO3"\s*\}/,
    /profile\s*==\s*"UNARMED"[\s\S]*?return\s*\{\s*"swingO1",\s*"swingO2",\s*"swingO3"\s*\}/,
  ];
  const candidatesOk = (body) => body != null
    && expectedCandidatePatterns.every((pattern) => pattern.test(body));
  const resolveOk = (body) => body != null
    && /GetCandidates\s*\(\s*profile\s*\)/.test(body)
    && /\(\(ordinal\s*-\s*1\)\s*%\s*count\)\s*\+\s*1/.test(body)
    && /playType\s*=\s*SpriteAnimClipPlayType\.Onetime/.test(body);
  if (!candidatesOk(candidates)) {
    fail("AvatarAttackActionResolverLogic candidate mapping drift");
  }
  if (!resolveOk(resolve)) {
    fail("AvatarAttackActionResolverLogic modulo/Onetime contract drift");
  }
  if (candidatesOk(candidates.replace(/ONE_HAND_SLASH/g, "BROKEN_SLASH"))
    || resolveOk(resolve.replace("% count", "/ count"))) {
    fail("audit mutation sentinel failed: candidate/modulo drift");
  }
}

function auditEquipmentData() {
  const equipment = readCsv(path.join(DATA_DIR, "EquipmentVisualData.csv"));
  if (equipment.headers.join(",") !== EQUIPMENT_HEADERS.join(",")) {
    fail(`EquipmentVisualData headers drift: ${equipment.headers.join(",")}`);
  }
  const weaponRuids = new Set();
  const profileCounts = {};
  let weaponCount = 0;
  for (const row of equipment.rows) {
    const isWeapon = row.avatarSlot === "ONE_HANDED_WEAPON" || row.avatarSlot === "TWO_HANDED_WEAPON";
    const profile = row.attackMotionProfile || "";
    if (isWeapon) {
      weaponCount += 1;
      if (!ALLOWED_PROFILES.has(profile)) {
        fail(`weapon ${row.templateId}: invalid or missing profile`);
      }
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
      profileCounts[profile] = (profileCounts[profile] || 0) + 1;
    } else if (profile !== "") {
      fail(`non-weapon ${row.templateId}: attackMotionProfile must be empty`);
    }
  }
  if (weaponCount !== 20) {
    fail(`expected 20 weapons, found ${weaponCount}`);
  }
  return { weaponCount, profileCounts };
}

function auditAvatarVisualHeaders() {
  const avatar = readCsv(path.join(DATA_DIR, "AvatarVisualData.csv"));
  if (avatar.headers.join(",") !== AVATAR_VISUAL_HEADERS.join(",")) {
    fail(`AvatarVisualData headers drift: ${avatar.headers.join(",")}`);
  }
}

const stats = { weaponCount: 0, profileCounts: {} };
try {
  auditMotionPresenter();
  auditCueSupport();
  auditReplayStateLifecycle();
  auditLegacyFacades();
  auditResolver();
  Object.assign(stats, auditEquipmentData());
  auditAvatarVisualHeaders();
} catch (error) {
  fail(error.message);
}

const result = {
  ok: failures.length === 0,
  failures,
  weaponCount: stats.weaponCount,
  profileCounts: stats.profileCounts,
};
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
