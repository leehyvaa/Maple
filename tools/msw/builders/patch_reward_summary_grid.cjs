"use strict";
// Reward summary / final settlement loot grid (2026-10-05). The one-column 76-unit rows showed four items and
// hid the rest below a drag; the list is now six icon slots per row like the mailbox attachments and the
// dungeon bag, and the item name/description moved into the shared monster-info card shown on hover
// (RewardSummaryUILogic.BindCellHover + MonsterInfoTooltipPresenterLogic). The slot is a Button, not a touch
// receiver, so the RecycleScrollView keeps the drag. GradeFrame comes from item_grade_frame_policy. Idempotent.
// Usage: node tools/msw/builders/patch_reward_summary_grid.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { authorInfoTooltip } = require("./lib/monster_info_tooltip_layout.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const part = id => manifest.assets.find(a => a.id === id).ruid;

const FILE = path.join(root, "ui", "RewardSummaryUI" + ".ui");
const W = "ScreenRoot/Window";
const CONTENT = `${W}/ScrollViewport/Content`;
const CELL = `${CONTENT}/ItemTemplate`;
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const COLUMNS = 6;
const SLOT = 94;
const GAP = 8;
// 620-wide content: 6 x 94 + 5 x 8 = 604, so 8 per side; three rows fit the 340 viewport and the fourth peeks.
const PAD_X = 8, PAD_Y = 10;
const ICON = 66;
const ICON_Y = 4;
// Left / top (RecycleScrollView.GetStartOffset): a short haul starts at the left edge like the bag and the mailbox
// attachments (2026-10-10; the centred row of two or three icons read as a layout mistake).
const ALIGN_TOP_LEFT = 0;

function applyRewardSummaryGrid(b) {
  b.patchComponent(CONTENT, "script.RecycleScrollView", {
    CrossAxisItemCount: COLUMNS, ChildAlignmentType: ALIGN_TOP_LEFT,
    Padding: { x: PAD_X, y: PAD_Y, z: PAD_X, w: PAD_Y },
  });
  // Spacing is a Vector2 script field the builder validator rejects; RewardSummaryUILogic.OnBeginPlay sets
  // Vector2(GAP, GAP) like the mailbox and quest recyclers.

  b.patch(CELL, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [SLOT, SLOT], enable: false });
  b.patchComponent(CELL, S, { ImageRUID: { DataId: part("slot-empty") }, Type: 0, Color: { r: 1, g: 1, b: 1, a: 1 }, RaycastTarget: true });
  // Same tint states as the dispatch drop rows: a light hover lift without swapping the slot art.
  b.upsertComponent(CELL, B, { "@type": B, Enable: true, Transition: 1, KeyCode: 0,
    Colors: { NormalColor: { r: 1, g: 1, b: 1, a: 1 }, HighlightedColor: { r: 0.96, g: 0.98, b: 1, a: 1 },
      PressedColor: { r: 0.78, g: 0.84, b: 0.94, a: 1 }, SelectedColor: { r: 1, g: 1, b: 1, a: 1 },
      DisabledColor: { r: 0.7, g: 0.73, b: 0.79, a: 0.75 }, ColorMultiplier: 1, FadeDuration: 0.1 } });

  b.patch(`${CELL}/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, ICON_Y], rect_size: [ICON, ICON] });
  b.patchComponent(`${CELL}/Icon`, S, { RaycastTarget: false, PreserveSprite: 0 });
  if (b.find(`${CELL}/Label`)) b.remove(`${CELL}/Label`);
  b.patch(`${CELL}/Quantity`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, -(SLOT / 2) + 16], rect_size: [SLOT - 10, 26] });
  b.patchComponent(`${CELL}/Quantity`, T, { FontSize: 20, MaxSize: 20, MinSize: 14, BestFit: true, FontStyle: 1,
    HorizontalAlignment: 4, VerticalAlignment: 512, FontColor: { r: 1, g: 1, b: 1, a: 1 },
    OutlineColor: { r: 0.08, g: 0.13, b: 0.22, a: 1 }, OutlineWidth: 2 });
  if (b.hasComponent(`${CELL}/Quantity`, S)) b.patchComponent(`${CELL}/Quantity`, S, { RaycastTarget: false });

  const tip = `${W}/ItemTooltip`;
  authorInfoTooltip(b, tip);
  b.patch(tip, { display_order: 1000 });
  return b;
}

module.exports = { applyRewardSummaryGrid };

if (require.main === module) {
  const b = applyRewardSummaryGrid(UIBuilder.read(FILE));
  require("./patch_skill_stone_icons.cjs").applySkillStoneIcons(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/RewardSummaryUI", columns: COLUMNS, slot: SLOT, gap: GAP }));
}
