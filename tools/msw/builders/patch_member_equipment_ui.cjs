"use strict";
// Dungeon member equipment (2026-10-22). Re-running is idempotent and preserves existing UUIDs.
//   PartyStatusHudUI  PlayerPartyRoot/Member1..3 gain a ButtonComponent: a portrait tap on the map opens the window.
//   ManualExplorationUI Window/MemberEquipmentPanel  the member's weapon/armor/accessory cells over the map's left
//                     side. Cells are clones of the bag's ItemTemplate made by DungeonEquipmentUILogic.
// Usage: node tools/msw/builders/patch_member_equipment_ui.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const ext = String.fromCharCode(46) + "ui";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const WINDOW = "ScreenRoot/Window", BAG = `${WINDOW}/InventoryRoot`, PANEL = `${WINDOW}/MemberEquipmentPanel`;
// The map frame spans x -936..480 and y -260..516; the portrait rail ends near y 312.
const SIZE = [430, 470], POS = [-700, 40];

function placeChild(b, parent, name, after) {
  // Siblings sorted by displayOrder; `name` moves to sit right after `after`.
  const ui = "/ui/ManualExplorationUI/";
  const names = b.entities.map((e) => b._entityJson(e))
    .filter((j) => j.path.slice(0, j.path.lastIndexOf("/")) === ui + parent && j.name !== name)
    .sort((x, y) => x.displayOrder - y.displayOrder).map((j) => j.name);
  const at = names.indexOf(after) + 1;
  if (at === 0) throw new Error(`${parent}/${after} missing`);
  names.splice(at, 0, name);
  names.forEach((child, index) => b.patch(`${parent}/${child}`, { display_order: index }));
}

// Portrait buttons on the shared HUD: the card sprite stays, a ButtonComponent makes it tappable.
const hudFile = path.join(root, "ui", "PartyStatusHudUI" + ext);
const hud = UIBuilder.read(hudFile);
const mapFile = path.join(root, "ui", "ManualExplorationUI" + ext);
const b = UIBuilder.read(mapFile);
const button = structuredClone(b.getComponent(`${WINDOW}/AbandonButton`, B));
for (const index of [1, 2, 3]) {
  const card = `ScreenRoot/PlayerPartyRoot/Member${index}`;
  hud.upsertComponent(card, B, structuredClone(button));
  hud.patchComponent(card, S, { RaycastTarget: true });
}
hud.write(hudFile, { lint: true, strict: false });

const copy = (from, to, type) => b.upsertComponent(to, type, structuredClone(b.getComponent(from, type)));
b.sprite(PANEL, { pos: POS, rect_size: SIZE, enable: false, raycast: true });
copy(BAG, PANEL, S);
b.text(`${PANEL}/Title`, "", { pos: [0, 200], rect_size: [320, 44] });
copy(`${BAG}/Title`, `${PANEL}/Title`, T);
b.patchComponent(`${PANEL}/Title`, T, { Text: "", IsLocalizationKey: false });
b.button(`${PANEL}/CloseButton`, "", { pos: [175, 200], rect_size: [72, 72] });
for (const type of [S, B, T]) copy(`${BAG}/CloseButton`, `${PANEL}/CloseButton`, type);
b.sprite(`${PANEL}/CloseButton/Icon`, { pos: [0, 0], rect_size: [44, 44], raycast: false });
copy(`${BAG}/CloseButton/Icon`, `${PANEL}/CloseButton/Icon`, S);
// Three slot hosts; DungeonEquipmentUILogic clones a bag cell into each and labels it.
[["WEAPON", -132], ["ARMOR", 0], ["ACCESSORY", 132]].forEach(([slot, x]) => {
  b.empty(`${PANEL}/Slot${slot}`, { pos: [x, 70], rect_size: [120, 120] });
  b.text(`${PANEL}/Slot${slot}Label`, "ui.manual.equip.slot." + slot.toLowerCase(), { pos: [x, -8], rect_size: [124, 32] });
  copy(`${BAG}/DetailText`, `${PANEL}/Slot${slot}Label`, T);
  b.patchComponent(`${PANEL}/Slot${slot}Label`, T, { Text: "ui.manual.equip.slot." + slot.toLowerCase(),
    IsLocalizationKey: true, Alignment: 4 });
});
b.text(`${PANEL}/Hint`, "", { pos: [0, -82], rect_size: [400, 84] });
copy(`${BAG}/DetailText`, `${PANEL}/Hint`, T);
b.patchComponent(`${PANEL}/Hint`, T, { Text: "" });
for (const [name, x, key] of [["EquipButton", -100, "ui.manual.equip.equip"], ["UnequipButton", 100, "ui.manual.equip.unequip"]]) {
  b.button(`${PANEL}/${name}`, key, { pos: [x, -186], rect_size: [180, 60] });
  for (const type of [S, B, T]) copy(`${WINDOW}/AbandonButton`, `${PANEL}/${name}`, type);
  b.patchComponent(`${PANEL}/${name}`, T, { Text: key, IsLocalizationKey: true });
}
placeChild(b, WINDOW, "MemberEquipmentPanel", "NodeLootPanel");
b.write(mapFile, { lint: true, strict: false });
console.log(JSON.stringify({ panel: b.getId(PANEL),
  portraits: [1, 2, 3].map((i) => hud.getId(`ScreenRoot/PlayerPartyRoot/Member${i}`)) }));
