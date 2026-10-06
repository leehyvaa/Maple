"use strict";
// Rival-squad encounter popup (ManualExplorationUI EncounterRoot): each choice button carries an
// icon on its left — crossed swords (attack), allies (cooperate), back arrow (retreat). The button
// and text skin follow the dungeon theme through generate_dungeon_ui_skin.cjs bindings.
// Idempotent; bound button UUIDs are kept.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/ManualExplorationUI.ui");
const W = "ScreenRoot/EncounterRoot/Window";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const BUTTON_SIZE = [260, 94];
const BUTTON_PITCH = 300;
const ICON_SIZE = 52;
const ICON_X = -82;
// Left text padding keeps the label clear of the icon while it stays centred in the remaining width.
const TEXT_PAD_LEFT = 56;

const b = UIBuilder.read(FILE);
const choices = [["AttackButton", "icon-swords", -1], ["CooperateButton", "icon-alliance", 0], ["RetreatButton", "icon-back", 1]];
for (const [name, iconId, column] of choices) {
  const button = `${W}/${name}`;
  b.patch(button, { anchor: "bottom-center", pivot: [0.5, 0.5], pos: [column * BUTTON_PITCH, 72], rect_size: BUTTON_SIZE });
  // Start hidden; the encounter presenter enables cooperation only during Maker play.
  if (name === "CooperateButton") b.patch(button, { enable: false });
  b.patchComponent(button, T, { Padding: { left: TEXT_PAD_LEFT, right: 0, top: 0, bottom: 0 } });
  const icon = `${button}/ChoiceIcon`;
  if (!b.find(icon)) b.sprite(icon, { image_ruid: r[iconId], sprite_type: 0, color: "#FFFFFF", rect_size: [ICON_SIZE, ICON_SIZE], raycast: false });
  b.patch(icon, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [ICON_X, 0], rect_size: [ICON_SIZE, ICON_SIZE] });
  b.patchComponent(icon, S, { ImageRUID: { DataId: r[iconId] }, Type: 0, RaycastTarget: false, PreserveSprite: 0,
    Color: { r: 1, g: 1, b: 1, a: 1 } });
}

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ManualExplorationUI.ui", entities: b.listEntities().length }));
