"use strict";
// Manual exploration tactical menu (전술행동 → 매복·흔적 제거): two authored buttons in one row
// above Action2Button, each with an icon on the left. ManualExplorationUILogic.EnsureTacticalMenu
// binds them by name (it no longer clones Action2Button); the dungeon skin paints them through
// generate_dungeon_ui_skin.cjs bindings (BTN_SECONDARY / TEXT_ON_SECONDARY). Idempotent.
// 야영하기 moved out of the menu onto Action1Button (2026-10-11): the old TacticalCampBtn is removed and
// Action1Button carries a CampIcon child that ManualExplorationMapPresenterLogic shows only while it camps.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/ManualExplorationUI.ui");
const PANEL = "ScreenRoot/Window/CommandPanel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const SIZE = [196, 88];
const PITCH = 206;
// The row clears the cooldown caption that sits on top of the action buttons.
const GAP_ABOVE_CAPTION = 6;
const ICON_SIZE = 48;
const ICON_X = -66;
const TEXT_PAD_LEFT = 50;
// Five-glyph labels (흔적지우기) must clear the icon, so the label tops out below the 24 default.
const FONT_MAX = 22;
// Above everything else in the command panel, like the runtime clones it replaces.
const DISPLAY_ORDER = 1000;
const choices = [["TacticalAmbushBtn", "ui.manual.tactical_ambush", "icon-ambush"],
  ["TacticalTraceBtn", "ui.manual.tactical_trace", "icon-erase-tracks"]];
// Camp icon on the left of Action1Button (300 wide): clears a centered four-glyph label.
const CAMP_ICON = `${PANEL}/Action1Button/CampIcon`;
const CAMP_ICON_X = -112;

const b = UIBuilder.read(FILE);
// Replace only the tactical images without rebuilding the current button layout.
if (process.argv.includes("--icons-only")) {
  for (const [name, , iconId] of choices) {
    if (!r[iconId]) throw new Error(`Missing tactical icon ${iconId}`);
    b.patchComponent(`${PANEL}/${name}/Icon`, S, { ImageRUID: { DataId: r[iconId] } });
  }
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ iconsUpdated: choices.map(([name, , iconId]) => ({ name, ruid: r[iconId] })) }));
  process.exit(0);
}
if (b.find(`${PANEL}/TacticalCampBtn`)) b.remove(`${PANEL}/TacticalCampBtn`);
if (!r["icon-camp"]) throw new Error("Missing camp icon icon-camp");
if (!b.find(CAMP_ICON)) b.sprite(CAMP_ICON, { image_ruid: r["icon-camp"], sprite_type: 0, color: "#FFFFFF", rect_size: [ICON_SIZE, ICON_SIZE], raycast: false });
b.patch(CAMP_ICON, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [CAMP_ICON_X, 0], rect_size: [ICON_SIZE, ICON_SIZE] });
b.patchComponent(CAMP_ICON, S, { ImageRUID: { DataId: r["icon-camp"] }, Type: 0, RaycastTarget: false, PreserveSprite: 0, Color: { r: 1, g: 1, b: 1, a: 1 } });
const anchor = b.getComponent(`${PANEL}/Action2Button`, U);
const action = { x: anchor.anchoredPosition.x, y: anchor.anchoredPosition.y, h: anchor.RectSize.y };
const skin = b.getComponent(`${PANEL}/Action2Button`, S).ImageRUID.DataId;
const caption = b.getComponent(`${PANEL}/Action2CooldownText`, U);
const rowY = caption.anchoredPosition.y + caption.RectSize.y / 2 + GAP_ABOVE_CAPTION + SIZE[1] / 2;
// The node-function "남은 시간" chip (Action1CooldownText, 30px tall over Action1Button) shares this gap; the row must stay above it.
const nodeCaption = b.getComponent(`${PANEL}/Action1CooldownText`, U);
if (nodeCaption.anchoredPosition.y + nodeCaption.RectSize.y / 2 > rowY - SIZE[1] / 2) throw new Error("Tactical row would overlap Action1CooldownText");

choices.forEach(([name, label, iconId], index) => {
  const button = `${PANEL}/${name}`;
  const pos = [action.x + (index - 0.5) * PITCH, rowY];
  if (!b.find(button)) b.button(button, label, { rect_size: SIZE, pos, font_size: FONT_MAX, image_ruid: skin, bg_color: "#FFFFFF", alpha: 1, color: "#FFF8E8" });
  b.patch(button, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: SIZE, display_order: DISPLAY_ORDER + index, enable: false });
  b.patchComponent(button, S, { ImageRUID: { DataId: skin }, Type: 1 });
  b.patchComponent(button, T, { Font: "Maple", FontSize: FONT_MAX, FontStyle: 1, BestFit: true, MinSize: 16, MaxSize: FONT_MAX, Overflow: 1,
    HorizontalAlignment: 2, VerticalAlignment: 512, Padding: { left: TEXT_PAD_LEFT, right: 6, top: 0, bottom: 0 } });
  const icon = `${button}/Icon`;
  if (!b.find(icon)) b.sprite(icon, { image_ruid: r[iconId], sprite_type: 0, color: "#FFFFFF", rect_size: [ICON_SIZE, ICON_SIZE], raycast: false });
  b.patch(icon, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [ICON_X, 0], rect_size: [ICON_SIZE, ICON_SIZE] });
  b.patchComponent(icon, S, { ImageRUID: { DataId: r[iconId] }, Type: 0, RaycastTarget: false, PreserveSprite: 0, Color: { r: 1, g: 1, b: 1, a: 1 } });
});

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ManualExplorationUI.ui", rowY, xs: choices.map((_, i) => action.x + (i - 0.5) * PITCH), campIcon: CAMP_ICON_X }));
