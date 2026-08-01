const { UIBuilder } = require("../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const OUTPUT = "ui/ExpeditionMaintenanceUI.ui";
const R = {
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  active: "99804bf8e8f44fbf9e1efc2b6c1f1a0",
};
const b = UIBuilder.read(OUTPUT);
const equipment = "ScreenRoot/Window/EquipmentTab";
const categoryPanel = equipment + "/ItemPanel";
const gridPanel = equipment + "/EquipmentGridPanel";
const gridRoot = gridPanel + "/EquipmentGrid";

function patchText(path, fields) {
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    ...fields,
  });
}
function label(path, value, options) {
  b.text(path, value, options);
  patchText(path, {});
}
function tileButton(path, pos) {
  b.button(path, "", {
    pos,
    rect_size: [112, 104],
    font_size: 1,
    image_ruid: R.button,
    bg_color: "#FFF8E5",
    color: "#55351B",
  });
  patchText(path, {
    Text: "",
    FontStyle: 1,
    BestFit: true,
    MinSize: 1,
    MaxSize: 1,
    Overflow: 1,
  });
}

b.patch(equipment, { pos: [0, -90], rect_size: [1460, 560] });
b.patch(categoryPanel, { pos: [-50, 220], rect_size: [650, 72], display_order: 25 });
b.patch(categoryPanel + "/Title", { enable: false });
for (const name of ["WeaponSlotLabel", "ArmorSlotLabel", "AccessorySlotLabel"]) {
  b.patch(categoryPanel + "/" + name, { enable: false });
}
const categories = [
  ["WeaponItemButton", "무기", [-215, 0]],
  ["ArmorItemButton", "방어구", [0, 0]],
  ["AccessoryItemButton", "장신구", [215, 0]],
];
for (const [name, value, pos] of categories) {
  b.button(categoryPanel + "/" + name, value, {
    anchor: "middle-center",
    pos,
    rect_size: [190, 58],
    font_size: 22,
    image_ruid: R.button,
    bg_color: "#FFFFFF",
    color: "#55351B",
  });
  patchText(categoryPanel + "/" + name, {
    FontStyle: 1,
    BestFit: true,
    MinSize: 17,
    MaxSize: 22,
    Overflow: 1,
  });
}

if (!b.find(gridPanel)) {
  b.panel(gridPanel, {
    pos: [-50, -15],
    rect_size: [650, 470],
    color: "#FFF7DD",
    alpha: 1,
    display_order: 20,
  });
} else {
  b.patch(gridPanel, { pos: [-50, -15], rect_size: [650, 470], display_order: 20 });
}
if (!b.find(gridPanel + "/Title")) {
  label(gridPanel + "/Title", "보유 장비", {
    anchor: "top-center",
    pos: [0, -20],
    rect_size: [560, 42],
    size: 28,
    bold: true,
    color: "#55351B",
  });
} else {
  b.patch(gridPanel + "/Title", { anchor: "top-center", pos: [0, -20], rect_size: [560, 42] });
  patchText(gridPanel + "/Title", { Text: "보유 장비", FontSize: 28, Bold: true });
}
if (!b.find(gridRoot)) {
  b.empty(gridRoot, {
    anchor: "middle-center",
    pos: [0, -6],
    rect_size: [650, 440],
  });
} else {
  b.patch(gridRoot, { anchor: "middle-center", pos: [0, -6], rect_size: [650, 440] });
}

const props = {};
for (let index = 1; index <= 20; index += 1) {
  const column = (index - 1) % 5;
  const row = Math.floor((index - 1) / 5);
  const tile = gridRoot + "/EquipmentGridSlot" + index;
  const pos = [-260 + column * 130, 160 - row * 112];
  tileButton(tile, pos);
  const icon = tile + "/Icon";
  const name = tile + "/NameLabel";
  const owner = tile + "/OwnerLabel";
  b.sprite(icon, {
    pos: [0, 24],
    rect_size: [72, 64],
    image_ruid: "",
    color: "#FFFFFF",
    alpha: 1,
    raycast: false,
    display_order: 2,
  });
  label(name, "", {
    pos: [0, -31],
    rect_size: [104, 18],
    size: 14,
    color: "#55351B",
    alignment: 4,
    bestfit: true,
    min_size: 10,
    max_size: 14,
    overflow: 1,
    raycast: false,
    display_order: 3,
  });
  label(owner, "", {
    pos: [0, -48],
    rect_size: [104, 16],
    size: 12,
    color: "#725335",
    alignment: 4,
    bestfit: true,
    min_size: 9,
    max_size: 12,
    overflow: 1,
    raycast: false,
    display_order: 4,
  });
  props["EquipmentGridSlot" + index] = tile;
}

b.patch(equipment + "/CurrentPanel", {
  pos: [430, -15],
  rect_size: [430, 470],
  display_order: 20,
});
b.patch(equipment + "/CurrentPanel/Title", {
  anchor: "top-center",
  pos: [0, -24],
  rect_size: [390, 44],
});
patchText(equipment + "/CurrentPanel/Title", {
  Text: "장비 상세",
  FontSize: 30,
  Bold: true,
  BestFit: true,
  MinSize: 24,
  MaxSize: 30,
});
b.patch(equipment + "/CurrentPanel/EquipmentText", {
  anchor: "top-center",
  pos: [0, 62],
  rect_size: [390, 78],
});
patchText(equipment + "/CurrentPanel/EquipmentText", {
  FontSize: 18,
  BestFit: true,
  MinSize: 13,
  MaxSize: 18,
  Overflow: 2,
});
b.patch(equipment + "/ItemInfoText", {
  anchor: "middle-center",
  pos: [430, 12],
  rect_size: [390, 270],
});
patchText(equipment + "/ItemInfoText", {
  FontSize: 21,
  BestFit: true,
  MinSize: 15,
  MaxSize: 21,
  Overflow: 2,
});
b.patch(equipment + "/DamageReductionText", { enable: false });
for (const name of ["EquipButton", "UnequipButton"]) {
  b.patch(equipment + "/" + name, {
    anchor: "middle-center",
    pos: [430, -188],
    rect_size: [190, 70],
  });
}
b.patch(equipment + "/DismantleButton", {
  anchor: "middle-center",
  pos: [430, -242],
  rect_size: [190, 54],
});
patchText(equipment + "/EquipButton", { FontSize: 22, BestFit: true, MinSize: 17, MaxSize: 22 });
patchText(equipment + "/UnequipButton", { FontSize: 22, BestFit: true, MinSize: 17, MaxSize: 22 });
patchText(equipment + "/DismantleButton", { FontSize: 18, BestFit: true, MinSize: 14, MaxSize: 18 });

b.write(OUTPUT, {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua",
    props,
  },
});
console.log(JSON.stringify({
  output: OUTPUT,
  entities: b.listEntities().length,
  bound: Object.keys(props).length,
}));
