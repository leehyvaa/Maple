"use strict";
// Skill learning (SkillChoiceUI SKILL mode, "장착하시겠습니까?" step): the member's current slots
// are previewed as one row of read-only icon boxes that reuse the maintenance character-detail
// skill box stack (88 frame / 72 inset / 64 icon, 96px step). SkillChoiceUILogic tints each frame
// with the maintenance slot palette (locked gray, ultimate purple, active blue, passive olive)
// and swaps the row for the clickable empty/locked slot buttons once the player accepts.
// The new-skill card keeps only name + kind/grade/slot line, so its description entity is hidden.
// Only Body/SkillIconRow (new), NewSkillCard/Desc (enable) and NewSkillCard/Name·Meta (centred rect)
// are touched; bound UUIDs are kept.
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui/SkillChoiceUI.ui");
const MAINT = path.join(root, "ui/ExpeditionMaintenanceUI.ui");
const B = "ScreenRoot/Window/Body";
const ROW = `${B}/SkillIconRow`;
const S = "MOD.Core.SpriteGUIRendererComponent";
const SLOT_COUNT = 5, STEP = 96;
// Authored row sits where the five slot buttons stand in the wide layout; the growth layout
// re-places it from SkillChoiceUILogic.ConfigureGrowthLayout.
const ROW_POS = [0, -18], ROW_SIZE = [SLOT_COUNT * STEP + 24, 116];

// Maintenance skill box visuals are read through the builder so both screens share one look.
const FALLBACK = "59fb364bec784f429d532d04db8d221a"; // UI.BLUE_PANEL_SAFE.CONTENT
function maintenanceSkin() {
  const m = UIBuilder.read(MAINT);
  const box = "ScreenRoot/Window/CharacterTab/AvatarPanel/SkillBoxContainer";
  const pick = (p, fallbackType) => {
    const c = m.find(p) ? m.getComponent(p, S) : null;
    return { ruid: c?.ImageRUID?.DataId || FALLBACK, type: c?.Type ?? fallbackType,
      color: c?.Color || { r: 1, g: 1, b: 1, a: 1 } };
  };
  return { container: pick(box, 1), frame: pick(`${box}/SkillBoxTemplate`, 1),
    inset: pick(`${box}/SkillBoxTemplate/Inset`, 1), icon: pick(`${box}/SkillBoxTemplate/Icon`, 0) };
}

function skinned(b, p, skin, pos, size, { raycast = false, enable } = {}) {
  b.sprite(p, { image_ruid: skin.ruid, sprite_type: skin.type, color: "#FFFFFF", pos, rect_size: size,
    raycast, anchor: "middle-center", pivot: [0.5, 0.5] });
  b.patchComponent(p, S, { ImageRUID: { DataId: skin.ruid }, Type: skin.type, Color: skin.color,
    PreserveSprite: 0, LocalPosition: { x: 0, y: 0 }, RaycastTarget: raycast, Outline: false });
  if (enable != null) b.patch(p, { enable });
}

function apply(b, skin = maintenanceSkin()) {
  // Hidden until RenderSlotIconRow shows it for the decision step.
  skinned(b, ROW, skin.container, ROW_POS, ROW_SIZE, { enable: false });
  for (let i = 1; i <= SLOT_COUNT; i++) {
    const box = `${ROW}/Box${i}`;
    // The frame is the hover target (shared learning tooltip); inset and icon never take the pointer.
    skinned(b, box, skin.frame, [(i - (SLOT_COUNT + 1) / 2) * STEP, 0], [88, 88], { raycast: true });
    if (!b.hasComponent(box, "MOD.Core.UITouchReceiveComponent")) b.addComponent(box, "MOD.Core.UITouchReceiveComponent");
    skinned(b, `${box}/Inset`, skin.inset, [0, 0], [72, 72]);
    skinned(b, `${box}/Icon`, skin.icon, [0, 0], [64, 64], { enable: false });
    b.patch(`${box}/Inset`, { display_order: 0 });
    b.patch(`${box}/Icon`, { display_order: 1 });
  }
  // Description lives in the icon hover tooltip; the card shows name and kind · grade · slots only.
  if (b.find(`${B}/NewSkillCard/Desc`)) b.patch(`${B}/NewSkillCard/Desc`, { enable: false });
  // Without the description line the name/meta pair is centred vertically. Authored here (not only in
  // SkillChoiceUILogic) so HubThemeCatalogLogic, which re-applies its snapshot rect on every navigation, keeps it.
  for (const [name, pos, size] of [["Name", [-60, 19], [700, 44]], ["Meta", [-10, -24], [800, 30]]]) {
    const p = `${B}/NewSkillCard/${name}`;
    if (b.find(p)) b.patch(p, { pos, rect_size: size });
  }
  return b;
}

module.exports = { apply, maintenanceSkin };

if (require.main === module) {
  const b = apply(UIBuilder.read(FILE));
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/SkillChoiceUI.ui", entities: b.listEntities().length }));
}
