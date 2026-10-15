"use strict";
// In-battle live combat analysis (2026-10-13): a [전투 분석] toggle on the left edge under the party
// portraits and a dark HUD panel that slides out from the left. Each of the three rows carries the
// member's own portrait flush against the left edge, the name, and damage dealt / damage taken /
// support bars (support = healing + shield segments, like CombatReportUI). Each metric is a sword /
// shield / lime-plus icon (hover shows a one-line tooltip) with a square bar right beside it and the
// value right after the bar, which keeps the panel narrow (2026-10-13 feedback). Values are written at
// runtime by CombatLiveAnalysisUILogic; the panel's authored spot is its open position.
// 2026-10-13 (2): the battle screen no longer shows the top-left portrait/HP cards, so the toggle moves up to
// their spot, and each member's active skill icons (clockwise cooldown, CombatInspectionPresenterLogic.HudSkills)
// sit in a row in the gap below that member's card instead of under the HUD portrait.
// Idempotent: creators upsert, so re-running keeps entity ids and rebinds the same properties.
// Usage: node tools/msw/builders/patch_party_status_live_analysis.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { cooldown } = require("./lib/skill_icon_ui.cjs");

const FILE = path.join(root, "ui", "PartyStatusHudUI" + ".ui");
const MLUA = "RootDesk/MyDesk/Replay/UI/CombatLiveAnalysisUILogic.mlua";
const T = "MOD.Core.TextGUIRendererComponent";
const HUD_FRAME = "0f4b90db8a87477e9c7a962b045f90eb";   // member PortraitFrame
const BAR = "de1380bc4dda462a81801d6c31f252ba";         // report / HP bar track and fill
// Battle-screen blue sky parts: the toggle uses the [전투 시작] skin, the panel the combat report's ice-blue card.
const BLUE = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const { R: THEME } = require("./lib/dungeon_explorers_theme.cjs"); // arrowRight / dropdown chevrons (shop)
// Metric icons (group D3vBO, Assets/UI/LiveAnalysis): blue sword, blue shield, thick lime plus.
const ICON = { Damage: "ee09c463cab54a19b805121539efb38a", Taken: "6f6740e34eba49c695e794b764c0277e",
  Support: "37ad4506782340f492f7ce8dda95509b" };
const LOOK = {                                          // placeholder look; runtime applies each member's appearance
  CustomBodyEquip: "3cf4cb29ae344577b9eed37e531688a4",
  CustomHairEquip: "0cc2f40189c541e386db182b4cb81350",
  CustomFaceEquip: "081392f20552422eabfa0b1f932e329c",
  CustomCoatEquip: "ccdf63054b0c4497a41cec2f9dcf6fe8",
  CustomPantsEquip: "c7d62b453c3a429cbfb7214b6d93cf15",
  CustomShoesEquip: "8a67bb2ad02044f09b014e21b2949283",
};
const COLORS = {
  frame: { r: 0.16, g: 0.24, b: 0.38, a: 1 },
  navy: { r: 0.12, g: 0.2, b: 0.35, a: 1 },
  damage: { r: 0.851, g: 0.2941, b: 0.2627, a: 1 },
  taken: { r: 0.4784, g: 0.4314, b: 0.6588, a: 1 },
  healing: { r: 0.349, g: 0.7451, b: 0.4706, a: 1 },
  shield: { r: 0.3333, g: 0.6627, b: 0.9098, a: 1 },
  white: { r: 1, g: 1, b: 1, a: 1 },
  track: { r: 0.2, g: 0.29, b: 0.45, a: 1 },   // square empty track (the rounded bar-track caps were dropped)
};

// Layout (UI px, top-left anchored): the toggle takes the old HUD portrait spot at the top-left.
const ROOT = "ScreenRoot/LiveAnalysis";
const ROW_H = 128, ROW_GAP = 8, PAD = 12, ROW_INSET = 8;
const PORTRAIT = 104, MASK = 96;
const TEXT_X = PAD + PORTRAIT + 12, ICON_SIZE = 26, BAR_X = TEXT_X + ICON_SIZE + 6, BAR_W = 170, BAR_H = 16;
const VALUE_X = BAR_X + BAR_W + 6, VALUE_W = 64;
const PANEL_W = 2 * ROW_INSET + VALUE_X + VALUE_W + PAD;
const TIP_W = 150, TIP_H = 34;
// Skill row in the gap under each card: up to six 40px icons side by side (same slot art as the old HUD row).
const SKILL = 40, SKILL_GAP_X = 6, SKILL_TOP = 6, SKILL_ROW_H = SKILL_TOP + SKILL + 6;
const FLAT = "c26a3cc43a2347979a54ad4d35292271";
const S = "MOD.Core.SpriteGUIRendererComponent";

const b = UIBuilder.read(FILE);

function text(p, opts) {
  b.text(p, "", { anchor: "top-left", pivot: [0, 1], size: 16, color: COLORS.navy, alignment: 3,
    bestfit: true, min_size: 10, max_size: opts.size || 16, ...opts });
  b.patchComponent(p, T, { Font: "Maple" });
}

const ROW_STEP = ROW_H + SKILL_ROW_H + ROW_GAP;
const panelHeight = PAD + 3 * ROW_H + 3 * SKILL_ROW_H + 2 * ROW_GAP + PAD;
b.empty(ROOT, { anchor: "top-left", pivot: [0, 1], pos: [0, -24], rect_size: [PANEL_W + 16, 100 + panelHeight], enable: false });
// Blue primary button like [전투 시작] with a white label on the left and a chevron on the right shows the state (">" closed, down arrow open).
const toggle = `${ROOT}/ToggleButton`;
b.button(toggle, "", {
  anchor: "top-left", pivot: [0, 1], pos: [16, 0], rect_size: [220, 88], font_size: 24,
  color: COLORS.white, image_ruid: BLUE["button-primary-safe"], bg_color: "#FFFFFF", sprite_type: 1,
});
b.patchComponent(toggle, T, { Font: "Maple" });
text(`${toggle}/Label`, { anchor: "middle-left", pivot: [0, 0.5], pos: [24, 0], rect_size: [140, 44],
  size: 24, color: COLORS.white, alignment: 4 });
for (const [name, ruid, enable] of [["ArrowClosed", THEME.arrowRight, true], ["ArrowOpen", THEME.dropdown, false]]) {
  b.sprite(`${toggle}/${name}`, { anchor: "middle-right", pivot: [1, 0.5], pos: [-20, 0], rect_size: [36, 36],
    image_ruid: ruid, color: COLORS.white, sprite_type: 0, raycast: false, enable });
}

b.panel(`${ROOT}/Panel`, {
  anchor: "top-left", pivot: [0, 1], pos: [0, -100], rect_size: [PANEL_W, panelHeight],
  image_ruid: BLUE["panel-content"], color: COLORS.white, sprite_type: 1, raycast: false, enable: false,
});

for (let i = 1; i <= 3; i += 1) {
  const row = `${ROOT}/Panel/Row${i}`;
  // The row entity carries the report's row card itself, so it draws beneath its children.
  b.panel(row, { anchor: "top-left", pivot: [0, 1], pos: [ROW_INSET, -(PAD + (i - 1) * ROW_STEP)], rect_size: [PANEL_W - 2 * ROW_INSET, ROW_H],
    image_ruid: BLUE["panel-row"], color: COLORS.white, sprite_type: 1, raycast: false });
  b.panel(`${row}/Frame`, {
    anchor: "top-left", pivot: [0, 1], pos: [PAD, -(ROW_H - PORTRAIT) / 2], rect_size: [PORTRAIT, PORTRAIT],
    image_ruid: HUD_FRAME, color: COLORS.frame, sprite_type: 1, raycast: false,
  });
  b.mask(`${row}/Frame/PortraitMask`, { shape: 0, anchor: "middle-center", pos: [0, 0], rect_size: [MASK, MASK], alpha: 0 });
  // Same face crop proportions as the HUD card (150x220 at +20,-14 inside a 128 mask), scaled to 96.
  const avatarPath = `${row}/Frame/PortraitMask/Avatar`;
  b.avatar(avatarPath, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [15, -10], rect_size: [112, 165],
    preserve_avatar: 0, play_rate: 0, raycast: false });
  const costume = { "@type": "MOD.Core.CostumeManagerComponent", DefaultEquipUserId: "", UseCustomEquipOnly: true, ...LOOK, Enable: true };
  if (b.hasComponent(avatarPath, "MOD.Core.CostumeManagerComponent")) b.patchComponent(avatarPath, "MOD.Core.CostumeManagerComponent", costume);
  else b.addComponent(avatarPath, "MOD.Core.CostumeManagerComponent", costume);

  text(`${row}/Name`, { pos: [TEXT_X, -8], rect_size: [PANEL_W - 2 * ROW_INSET - TEXT_X - PAD, 26], size: 19, color: COLORS.navy, bold: true });
  const metrics = [["Damage", ["Fill", COLORS.damage]], ["Taken", ["Fill", COLORS.taken]],
    ["Support", ["HealingFill", COLORS.healing], ["ShieldFill", COLORS.shield]]];
  metrics.forEach(([name, ...fills], k) => {
    const y = -40 - k * 28;
    if (b.find(`${row}/${name}Label`)) b.remove(`${row}/${name}Label`);
    // Hover target: the icon itself raycasts so UITouchEnter/Exit can show the tooltip.
    b.sprite(`${row}/${name}Icon`, { anchor: "top-left", pivot: [0, 1], pos: [TEXT_X, y + 1], rect_size: [ICON_SIZE, ICON_SIZE],
      image_ruid: ICON[name], color: COLORS.white, sprite_type: 0, raycast: true });
    const bar = `${row}/${name}Bar`;
    b.sprite(bar, { anchor: "top-left", pivot: [0, 1], pos: [BAR_X, y - (24 - BAR_H) / 2], rect_size: [BAR_W, BAR_H],
      image_ruid: BAR, color: COLORS.track, sprite_type: 1, raycast: false });
    for (const [fillName, color] of fills) {
      b.sprite(`${bar}/${fillName}`, { anchor: "middle-left", pivot: [0, 0.5], pos: [0, 0], rect_size: [0, BAR_H],
        image_ruid: BAR, color, sprite_type: 1, raycast: false, enable: false });
    }
    text(`${row}/${name}Value`, { pos: [VALUE_X, y], rect_size: [VALUE_W, 24], color: COLORS.navy, alignment: 3 });
  });
  // Active skills in the gap below the card (a row child so it hides with the row).
  const skills = `${row}/Skills`;
  b.empty(skills, { anchor: "top-left", pivot: [0, 1], pos: [PAD, -(ROW_H + SKILL_TOP)],
    rect_size: [6 * SKILL + 5 * SKILL_GAP_X, SKILL], enable: false });
  for (let index = 1; index <= 6; index += 1) {
    const slot = `${skills}/Skill${index}`;
    b.panel(slot, { anchor: "top-left", pivot: [0, 1], pos: [(index - 1) * (SKILL + SKILL_GAP_X), 0],
      rect_size: [SKILL, SKILL], image_ruid: FLAT, sprite_type: 1,
      color: { r: 0.11, g: 0.16, b: 0.23, a: 0.92 }, raycast: true, enable: false });
    if (!b.hasComponent(slot, "MOD.Core.UITouchReceiveComponent")) b.addComponent(slot, "MOD.Core.UITouchReceiveComponent");
    b.sprite(`${slot}/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [SKILL - 4, SKILL - 4],
      sprite_type: 0, color: "#FFFFFF", raycast: false });
    // Square skill sprites have an authored corner pivot; use the UI rect, not the source pivot.
    b.patchComponent(`${slot}/Icon`, S, { PreserveSprite: 0, LocalPosition: { x: 0, y: 0 } });
    cooldown(b, slot, SKILL);
  }
}

// One-line hover tooltip; authored last so it draws above the rows. Runtime moves it over the hovered icon.
b.panel(`${ROOT}/Panel/Tooltip`, { anchor: "top-left", pivot: [0, 0], pos: [TEXT_X, -40], rect_size: [TIP_W, TIP_H],
  image_ruid: BLUE["panel-dark"], color: COLORS.white, sprite_type: 1, raycast: false, enable: false });
text(`${ROOT}/Panel/Tooltip/Label`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [TIP_W - 16, TIP_H - 6],
  size: 16, color: COLORS.white, alignment: 4 });

b.write(FILE, {
  lint: true, strict: true,
  bind: {
    mlua: MLUA,
    props: {
      Root: ROOT,
      ToggleButton: `${ROOT}/ToggleButton`,
      ToggleLabel: `${ROOT}/ToggleButton/Label`,
      ArrowClosed: `${ROOT}/ToggleButton/ArrowClosed`,
      ArrowOpen: `${ROOT}/ToggleButton/ArrowOpen`,
      Panel: `${ROOT}/Panel`,
      Row1: `${ROOT}/Panel/Row1`,
      Row2: `${ROOT}/Panel/Row2`,
      Row3: `${ROOT}/Panel/Row3`,
      Tooltip: `${ROOT}/Panel/Tooltip`,
      TooltipLabel: `${ROOT}/Panel/Tooltip/Label`,
    },
  },
});
console.log(JSON.stringify({ output: "ui/PartyStatusHudUI", entities: b.listEntities().length }));
