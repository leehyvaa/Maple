// Rebuilds the CombatReportUI member row portrait so the settlement report shows the same
// face crop as the map-node party HUD, and drops the per-member current-HP line.
//
// The crop values are NOT re-authored here: they are read from the party HUD rule CSV and
// scaled by the report row's narrower portrait box, so the two screens cannot drift apart.
const fs = require("node:fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const RULE_CSV = "RootDesk/MyDesk/Data/Catalogs/PartyStatusHudPresentationRuleData.csv";
const TARGET = "ui/CombatReportUI.ui";
const ROW = "ScreenRoot/SafeArea/Window/MemberList/ItemTemplate";
// Same neutral 1x1 sprite the party HUD portrait mask uses; alpha 0 keeps it invisible.
const MASK_RUID = "2860136c06ab075439721c027de365af";
// Report row portrait box: keeps the authored 88px-wide slot and its -20 bottom edge.
const REPORT_MASK_WIDTH = 88;
const REPORT_MASK_CENTER = [-455, 24];

function loadRules(csvPath) {
  const lines = fs.readFileSync(csvPath, "utf8").trim().split(/\r?\n/);
  const header = lines[0].split(",");
  const idx = Object.fromEntries(header.map((h, i) => [h, i]));
  const rules = {};
  for (let i = 1; i < lines.length; i += 1) {
    const cols = lines[i].split(",");
    if ((cols[idx.enabled] || "") !== "true") continue;
    const id = (cols[idx.ruleId] || "").toUpperCase();
    const value = Number(cols[idx.value]);
    if (!id || Number.isNaN(value)) throw new Error(`Invalid rule row: ${lines[i]}`);
    rules[id] = value;
  }
  for (const id of [
    "PORTRAIT_MASK_WIDTH", "PORTRAIT_MASK_HEIGHT",
    "AVATAR_WIDTH", "AVATAR_HEIGHT", "AVATAR_X_OFFSET", "AVATAR_Y_OFFSET",
  ]) {
    if (rules[id] == null) throw new Error(`Missing required HUD rule ${id}`);
  }
  return rules;
}

const RULES = loadRules(RULE_CSV);
const scale = REPORT_MASK_WIDTH / RULES.PORTRAIT_MASK_WIDTH;
const round = (value) => Math.round(value * scale);
const MASK_SIZE = [REPORT_MASK_WIDTH, round(RULES.PORTRAIT_MASK_HEIGHT)];
const AVATAR_SIZE = [round(RULES.AVATAR_WIDTH), round(RULES.AVATAR_HEIGHT)];
const AVATAR_POS = [round(RULES.AVATAR_X_OFFSET), round(RULES.AVATAR_Y_OFFSET)];

const b = UIBuilder.read(TARGET);

// Carry the authored costume slots over so the row keeps its runtime-driven appearance contract.
const legacyAvatar = b.find(`${ROW}/Avatar`);
const legacyCostume = legacyAvatar
  ? (legacyAvatar.jsonString["@components"] || []).find(
      (component) => component["@type"] === "MOD.Core.CostumeManagerComponent",
    )
  : null;

b.mask(`${ROW}/PortraitMask`, {
  shape: 0,
  anchor: "middle-center",
  pos: REPORT_MASK_CENTER,
  pivot: [0.5, 0.5],
  rect_size: MASK_SIZE,
  image_ruid: MASK_RUID,
  alpha: 0,
});

b.avatar(`${ROW}/PortraitMask/Avatar`, {
  anchor: "middle-center",
  pos: AVATAR_POS,
  pivot: [0.5, 0.5],
  rect_size: AVATAR_SIZE,
  // None lets RectSize crop the bust inside the mask; AspectOnly would letterbox it back to full body.
  preserve_avatar: 0,
  play_rate: 0,
  raycast: false,
});
const costume = {
  "@type": "MOD.Core.CostumeManagerComponent",
  ...(legacyCostume || {}),
  DefaultEquipUserId: "",
  UseCustomEquipOnly: true,
  Enable: true,
};
delete costume["@type"];
if (b.hasComponent(`${ROW}/PortraitMask/Avatar`, "MOD.Core.CostumeManagerComponent")) {
  b.patchComponent(`${ROW}/PortraitMask/Avatar`, "MOD.Core.CostumeManagerComponent", costume);
} else {
  b.addComponent(`${ROW}/PortraitMask/Avatar`, "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent",
    ...costume,
  });
}

if (b.find(`${ROW}/Avatar`)) b.remove(`${ROW}/Avatar`);
// Current HP is settled elsewhere; the report row is a contribution breakdown only.
if (b.find(`${ROW}/HP`)) b.remove(`${ROW}/HP`);

b.write(TARGET);
console.log(`mask=${MASK_SIZE} avatar=${AVATAR_SIZE} pos=${AVATAR_POS}`);
