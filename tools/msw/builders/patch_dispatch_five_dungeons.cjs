const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");
const root = "ScreenRoot/Window/Content/DungeonStep";

function apply(b) {
  // Reuse the adopted card appearance; only fit five rows between guide and detail.
  const components = b.find(`${root}/Dungeon1Button`).jsonString["@components"];
  for (let index = 1; index <= 5; index++) {
    const path = `${root}/Dungeon${index}Button`;
    if (!b.find(path)) {
      b.button(path, "", { image_ruid: R.button });
      for (const component of components) b.upsertComponent(path, component["@type"], component);
      b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { Text: "" });
    }
    b.patch(path, { pos: [120, 184 - (index - 1) * 92], rect_size: [940, 80] });
    b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { FontSize: 26, MaxSize: 26, MinSize: 22 });
    b.patchComponent(path, "MOD.Core.ButtonComponent", { Selectable: false });
    const marker = `${path}/SelectionMark`;
    if (!b.find(marker)) {
      b.sprite(marker, { anchor: "middle-right", pivot: [1, 0.5], pos: [-18, 0],
        rect_size: [12, 48], image_ruid: "2860136c06ab075439721c027de365af", color: "#F4CB55", raycast: false, enable: false });
    }
    b.patch(marker, { rect_size: [12, 48] });
  }
}

module.exports = { apply };
if (require.main === module) {
  const b = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
  apply(b);
  b.write("ui/ExpeditionDispatchUI.ui", { bind: {
    mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua",
    props: { Dungeon4Button: `${root}/Dungeon4Button`, Dungeon5Button: `${root}/Dungeon5Button` },
  } });
}
