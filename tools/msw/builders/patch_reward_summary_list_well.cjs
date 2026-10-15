"use strict";
// Instant-reward list well (2026-10-03). The masked ScrollViewport was a flat cream rectangle (white sprite tinted
// 1/0.98/0.91), the last legacy surface inside the blue-sky reward window. The viewport keeps its plain sprite
// because MaskComponent clips with it (a rounded frame would cut the row corners); it is tinted pale blue and a
// panel-content frame drawn just behind it, 10 units larger on each side, supplies the bevelled well. Idempotent.
// Usage: node tools/msw/builders/patch_reward_summary_list_well.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { orderedChildren } = require("./lib/ui_display_order.cjs");

const FILE = path.join(root, "ui", "RewardSummaryUI" + ".ui");
const W = "ScreenRoot/Window";
const S = "MOD.Core.SpriteGUIRendererComponent", U = "MOD.Core.UITransformComponent";
// panel-inset is the dark navy well; the light bevelled card art matches the rows and the window body.
// The slice-safe copy (28px borders, 2px middle) keeps the short immediate-reward well (one row, 122 high since
// 2026-10-14) from minifying its middle into grey side smears; the 40px original only held up at 360.
const inset = require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.find(a => a.id === "panel-content-safe").ruid;

function applyRewardSummaryListWell(b) {
  const view = b.getComponent(`/ui/RewardSummaryUI/${W}/ScrollViewport`, U);
  const size = { x: view.RectSize.x + 20, y: view.RectSize.y + 20 };
  // Same anchors and pivot as the viewport; the position shifts by the pivot so both share one centre
  // (the viewport is top-pivoted, so the frame sits 10 higher).
  const pos = { x: view.anchoredPosition.x - (0.5 - view.Pivot.x) * 20, y: view.anchoredPosition.y - (0.5 - view.Pivot.y) * 20 };
  if (!b.find(`${W}/ListWell`)) b.sprite(`${W}/ListWell`, { image_ruid: inset, sprite_type: 1, color: "#FFFFFF", pos: [pos.x, pos.y], rect_size: [size.x, size.y], raycast: false });
  b.patchComponent(`${W}/ListWell`, U, { AnchorsMin: { ...view.AnchorsMin }, AnchorsMax: { ...view.AnchorsMax }, Pivot: { ...view.Pivot },
    anchoredPosition: pos, RectSize: size,
    OffsetMin: { x: pos.x - view.Pivot.x * size.x, y: pos.y - view.Pivot.y * size.y },
    OffsetMax: { x: pos.x + (1 - view.Pivot.x) * size.x, y: pos.y + (1 - view.Pivot.y) * size.y },
    UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  b.patchComponent(`${W}/ListWell`, S, { ImageRUID: { DataId: inset }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 }, RaycastTarget: false });
  b.patchComponent(`${W}/ScrollViewport`, S, { Color: { r: 0.9, g: 0.94, b: 0.99, a: 1 } });
  // The frame must draw under the viewport and its rows; every other sibling keeps its authored order.
  const kids = orderedChildren(b, `/ui/RewardSummaryUI/${W}`).filter(n => n !== "ListWell");
  const at = kids.indexOf("ScrollViewport");
  [...kids.slice(0, at), "ListWell", ...kids.slice(at)].forEach((n, i) => b.patch(`${W}/${n}`, { display_order: i }));
  return b;
}

module.exports = { applyRewardSummaryListWell };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyRewardSummaryListWell(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/RewardSummaryUI", listWell: true }));
}
