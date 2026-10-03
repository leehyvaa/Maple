"use strict";
// Combat skill HUD (2026-10-03).
// 1) The board's left "스킬" panel (Inspection/PartySkills) is removed. Each character's active skills now sit
//    under its own portrait in PartyStatusHudUI (Member{1..3}/Skills/Skill{1..6}, three per row) with the shared
//    clockwise cooldown overlay (skill_icon_ui.cooldown). Rival expedition cards get the same row.
// 2) Every committed active cast shows a card on the caster's side of the board: allies on the left
//    (Inspection/CastFeedParty), monsters / bosses / rival expeditions mirrored on the right
//    (Inspection/CastFeedEnemy). Five pooled cards per side; CombatSkillCastFeedPresenterLogic animates them.
// Idempotent: re-running keeps entity UUIDs. Usage: node tools/msw/builders/build_combat_skill_cast_hud.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { cooldown } = require("./lib/skill_icon_ui.cjs");

const S = "MOD.Core.SpriteGUIRendererComponent";
const TX = "MOD.Core.TextGUIRendererComponent";
const FLAT = "c26a3cc43a2347979a54ad4d35292271";
const ext = "." + "ui";

// ---- PartyStatusHudUI: skill rows under each portrait ------------------------------------------------------
const HUD_FILE = path.join(root, "ui", "PartyStatusHudUI" + ext);
const hud = UIBuilder.read(HUD_FILE);
const SLOT = 42, GAP_X = 7, GAP_Y = 4, PER_ROW = 3;
for (const side of ["PlayerPartyRoot", "RivalPartyRoot"]) {
  for (let member = 1; member <= 3; member++) {
    const card = `ScreenRoot/${side}/Member${member}`;
    if (!hud.find(card)) continue;
    // Directly under the HP bar (which ends at -160); the status strip is pushed below at runtime.
    const row = `${card}/Skills`;
    hud.empty(row, { anchor: "top-center", pivot: [0.5, 1], pos: [0, -166],
      rect_size: [PER_ROW * SLOT + (PER_ROW - 1) * GAP_X, 2 * SLOT + GAP_Y], enable: false });
    for (let index = 1; index <= 6; index++) {
      const slot = `${row}/Skill${index}`;
      const col = (index - 1) % PER_ROW, line = Math.floor((index - 1) / PER_ROW);
      hud.panel(slot, { anchor: "top-left", pivot: [0, 1], pos: [col * (SLOT + GAP_X), -line * (SLOT + GAP_Y)],
        rect_size: [SLOT, SLOT], image_ruid: FLAT, sprite_type: 1,
        color: { r: 0.11, g: 0.16, b: 0.23, a: 0.92 }, raycast: true, enable: false });
      hud.addComponent(slot, "MOD.Core.UITouchReceiveComponent");
      hud.sprite(`${slot}/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [SLOT - 4, SLOT - 4],
        sprite_type: 0, color: "#FFFFFF", raycast: false });
      // Square skill sprites have an authored corner pivot; use the UI rect, not the source pivot.
      hud.patchComponent(`${slot}/Icon`, S, { PreserveSprite: 0, LocalPosition: { x: 0, y: 0 } });
      cooldown(hud, slot, SLOT);
    }
  }
}
hud.write(HUD_FILE, { lint: true, strict: true });

// ---- ExpeditionPresentationUI: cast feeds, PartySkills removal ---------------------------------------------
const BOARD_FILE = path.join(root, "ui", "ExpeditionPresentationUI" + ext);
const b = UIBuilder.read(BOARD_FILE);
const overlay = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Inspection";
if (b.find(`${overlay}/PartySkills`)) b.remove(`${overlay}/PartySkills`);

const CARD_W = 400, CARD_H = 84, CARDS = 5, STEP = 92;
function label(p, mirror, y, h, size, color, bold) {
  b.text(p, "", { anchor: mirror ? "middle-right" : "middle-left", pivot: [mirror ? 1 : 0, 0.5], pos: [mirror ? -160 : 160, y],
    rect_size: [CARD_W - 176, h], size, color, bold, alignment: mirror ? 5 : 3, raycast: false });
  b.patch(p, { localize: false });
  b.patchComponent(p, TX, { Font: "Maple", AllowAutomaticTranslation: false, IsRichText: false });
}
for (const [side, mirror, accent] of [["Party", false, { r: 0.35, g: 0.78, b: 0.98, a: 1 }],
  ["Enemy", true, { r: 1, g: 0.42, b: 0.35, a: 1 }]]) {
  // Below the HUD portraits/skill rows (screen y ~330) and above the replay speed controls.
  const feed = `${overlay}/CastFeed${side}`;
  b.empty(feed, { anchor: mirror ? "top-right" : "top-left", pivot: [mirror ? 1 : 0, 1], pos: [mirror ? -12 : 12, -330],
    rect_size: [CARD_W, CARDS * STEP], enable: true });
  for (let index = 1; index <= CARDS; index++) {
    const card = `${feed}/Card${index}`;
    const edge = mirror ? "middle-right" : "middle-left";
    const px = (x) => (mirror ? -x : x);
    b.sprite(card, { anchor: mirror ? "bottom-right" : "bottom-left", pivot: [mirror ? 1 : 0, 0], pos: [0, 0],
      rect_size: [CARD_W, CARD_H], image_ruid: FLAT, sprite_type: 1,
      color: { r: 0.055, g: 0.075, b: 0.11, a: 0.86 }, raycast: false, enable: false });
    b.upsertComponent(card, "MOD.Core.CanvasGroupComponent", { Enable: true, GroupAlpha: 1, Interactable: false, BlocksRaycasts: false });
    b.sprite(`${card}/Accent`, { anchor: edge, pivot: [mirror ? 1 : 0, 0.5], pos: [0, 0], rect_size: [6, CARD_H - 20],
      image_ruid: FLAT, sprite_type: 1, color: accent, raycast: false });
    b.sprite(`${card}/PortraitFrame`, { anchor: edge, pivot: [mirror ? 1 : 0, 0.5], pos: [px(14), 0], rect_size: [70, 70],
      image_ruid: FLAT, sprite_type: 1, color: { r: 0.16, g: 0.21, b: 0.3, a: 1 }, raycast: false });
    b.mask(`${card}/PortraitFrame/Portrait`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [66, 66] });
    b.sprite(`${card}/PortraitFrame/Portrait/Monster`, { rect_size: [62, 62], sprite_type: 0, color: "#FFFFFF", raycast: false });
    b.patchComponent(`${card}/PortraitFrame/Portrait/Monster`, S, { PreserveSprite: 1 });
    b.avatar(`${card}/PortraitFrame/Portrait/Avatar`, { pos: [0, -18], rect_size: [76, 104], raycast: false, preserve_avatar: 0, play_rate: 0 });
    b.addComponent(`${card}/PortraitFrame/Portrait/Avatar`, "MOD.Core.CostumeManagerComponent");
    b.sprite(`${card}/IconFrame`, { anchor: edge, pivot: [mirror ? 1 : 0, 0.5], pos: [px(94), 0], rect_size: [56, 56],
      image_ruid: FLAT, sprite_type: 1, color: { r: 0.24, g: 0.3, b: 0.42, a: 1 }, raycast: false });
    b.sprite(`${card}/IconFrame/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [52, 52],
      sprite_type: 0, color: "#FFFFFF", raycast: false });
    b.patchComponent(`${card}/IconFrame/Icon`, S, { PreserveSprite: 0, LocalPosition: { x: 0, y: 0 } });
    label(`${card}/Caster`, mirror, 17, 26, 19, { r: 0.66, g: 0.72, b: 0.8, a: 1 }, false);
    label(`${card}/SkillName`, mirror, -12, 36, 26, "#FFFFFF", true);
  }
}
b.write(BOARD_FILE, { lint: true, strict: true });
console.log(JSON.stringify({ hud: "ui/PartyStatusHudUI", board: "ui/ExpeditionPresentationUI", feeds: 2, cards: CARDS }));
