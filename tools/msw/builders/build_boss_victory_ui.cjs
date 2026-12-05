"use strict";
// Shared-boss victory recap (2026-10-05). The reward overlay's flash, light band, burst and ribbon open a
// fanfare, then a dark board lists every party's contribution bar and a chip row shows this party's rewards.
// Art: the `reward-*`, `panel-*` and `bar-track` parts in Docs/Assets/HomeBlueSoftVolumeAssets.json (group D3vBO).
// BossVictoryOverlayLogic binds this tree and BossVictoryPresenterLogic clones the row/chip templates and draws
// every frame; this file only authors the resting layout. Idempotent: re-runs upsert the tree so entity UUIDs (and injected bindings) stay stable.
// Usage: node tools/msw/builders/build_boss_victory_ui.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { safePanelFor } = require("./lib/ui_nine_slice_policy.cjs");

const FILE = path.join(root, "ui", "BossVictoryUI" + ".ui");
const MLUA = path.join(root, "RootDesk/MyDesk/Shared/UIShell/Motion/BossVictoryOverlayLogic.mlua");
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const SQUARE = "2860136c06ab075439721c027de365af";
const navy = "#173D67";

// Same layer as the item-acquired overlay (45); the logic re-sorts siblings at open so PopupGroup/ToastGroup stay on top.
const b = require("node:fs").existsSync(FILE) ? UIBuilder.read(FILE) : new UIBuilder("BossVictoryUI", 45, true);

function canvas(p) {
  b.upsertComponent(p, "MOD.Core.CanvasGroupComponent", {
    "@type": "MOD.Core.CanvasGroupComponent", GroupAlpha: 1, Interactable: true, BlocksRaycasts: true, Enable: true,
  });
}
function art(p, id, options) {
  b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", raycast: false, ...options });
}
function label(p, value, options) {
  b.text(p, value, { color: "#FFFFFF", bold: true, outline: true, outline_color: navy, outline_width: 3, ...options });
  b.patchComponent(p, T, { Font: "Maple", BestFit: true, MinSize: options.min || 18, MaxSize: options.size, Overflow: 1 });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
canvas("ScreenRoot");
// Tap target for skip/close; the alpha animates from 0 to 0.8 at open.
b.button("ScreenRoot/Dim", "", { rect_size: [7680, 4320], bg_color: { r: 0.03, g: 0.05, b: 0.13, a: 0 }, image_ruid: SQUARE, sprite_type: 1 });
b.patchComponent("ScreenRoot/Dim", "MOD.Core.ButtonComponent", { Transition: 0 });
b.sprite("ScreenRoot/ScreenFlash", { rect_size: [7680, 4320], image_ruid: SQUARE, sprite_type: 1, color: { r: 1, g: 0.97, b: 0.85, a: 0 }, raycast: false });

b.empty("ScreenRoot/Stage", { rect_size: [1920, 1080] });
art("ScreenRoot/Stage/Burst", "reward-burst", { pos: [0, 380], rect_size: [1000, 1000], alpha: 0 });
art("ScreenRoot/Stage/Band", "reward-glow-band", { pos: [0, 390], rect_size: [2300, 300], alpha: 0 });
art("ScreenRoot/Stage/Flash", "reward-flash", { pos: [0, 390], rect_size: [700, 700], alpha: 0 });
b.basicParticle("ScreenRoot/Stage/Particle", {
  particle_type: 25, color: "#FFE9A8", pos: [0, 390], rect_size: [500, 300], loop: false, play_on_enable: false,
  particle_size: 1.4, particle_count: 1.5,
});

art("ScreenRoot/Stage/Ribbon", "reward-ribbon", { pos: [0, 400], rect_size: [800, 184] });
canvas("ScreenRoot/Stage/Ribbon");
label("ScreenRoot/Stage/Ribbon/Title", "보스 토벌!", { pos: [0, 4], rect_size: [560, 88], size: 54, min: 34, alignment: 4 });
b.empty("ScreenRoot/Stage/SubtitleGroup", { pos: [0, 284], rect_size: [900, 50] });
canvas("ScreenRoot/Stage/SubtitleGroup");
label("ScreenRoot/Stage/SubtitleGroup/BossName", "", { rect_size: [900, 50], size: 32, min: 22, alignment: 4 });

// Contribution board: six rows at most, strongest share first.
b.sprite("ScreenRoot/Stage/Board", { image_ruid: r["panel-dark"], sprite_type: 1, color: "#FFFFFF", pos: [0, 30], rect_size: [1100, 450], raycast: false });
canvas("ScreenRoot/Stage/Board");
label("ScreenRoot/Stage/Board/Header", "기여도", { pos: [0, 186], rect_size: [600, 46], size: 30, min: 22, alignment: 4 });
b.empty("ScreenRoot/Stage/Board/Rows", { pos: [0, 0], rect_size: [1040, 420] });
const row = "ScreenRoot/Stage/Board/Rows/RowTemplate";
b.empty(row, { rect_size: [1040, 56], enable: false });
canvas(row);
b.sprite(row + "/Highlight", { image_ruid: safePanelFor[r["panel-row"]], sprite_type: 1, color: { r: 1, g: 0.86, b: 0.45, a: 0.35 }, rect_size: [1040, 56], raycast: false });
label(row + "/Name", "", { anchor: "middle-left", pos: [24, 0], rect_size: [250, 44], size: 26, min: 16, alignment: 3 });
art(row + "/BarBg", "bar-track", { pos: [-10, 0], rect_size: [460, 22] });
b.sprite(row + "/BarBg/Fill", { anchor: "middle-left", pos: [0, 0], rect_size: [0, 22], image_ruid: SQUARE, sprite_type: 1, color: "#73B8FF", raycast: false });
label(row + "/Percent", "0.0%", { pos: [300, 0], rect_size: [120, 44], size: 26, min: 16, alignment: 5 });
label(row + "/Tag", "", { anchor: "middle-right", pos: [-20, 0], rect_size: [130, 40], size: 22, min: 14, alignment: 5 });

b.empty("ScreenRoot/Stage/BreakdownGroup", { pos: [0, -222], rect_size: [1100, 44] });
canvas("ScreenRoot/Stage/BreakdownGroup");
label("ScreenRoot/Stage/BreakdownGroup/Breakdown", "", { rect_size: [1100, 44], size: 24, min: 16, alignment: 4 });

// This party's committed boss cargo: one centred chip row, strongest tier first.
b.empty("ScreenRoot/Stage/RewardsGroup", { pos: [0, -340], rect_size: [1500, 210] });
canvas("ScreenRoot/Stage/RewardsGroup");
label("ScreenRoot/Stage/RewardsGroup/Title", "내 보상", { pos: [0, 78], rect_size: [900, 42], size: 26, min: 18, alignment: 4 });
label("ScreenRoot/Stage/RewardsGroup/Empty", "", { pos: [0, -10], rect_size: [1000, 44], size: 24, min: 16, alignment: 4 });
b.empty("ScreenRoot/Stage/RewardsGroup/Rewards", { pos: [0, -14], rect_size: [1460, 140] });
const chip = "ScreenRoot/Stage/RewardsGroup/Rewards/RewardTemplate";
b.empty(chip, { rect_size: [130, 130], enable: false });
canvas(chip);
art(chip + "/Glow", "reward-card-glow", { rect_size: [168, 168], alpha: 0 });
b.empty(chip + "/Body", { rect_size: [120, 120] });
b.sprite(chip + "/Body/Card", { image_ruid: r["reward-card"], sprite_type: 1, color: "#FFFFFF", rect_size: [120, 120], raycast: false });
b.sprite(chip + "/Body/Icon", { image_ruid: r["icon-chest"], sprite_type: 0, color: "#FFFFFF", pos: [0, 6], rect_size: [80, 80], raycast: false });
b.patchComponent(chip + "/Body/Icon", S, { PreserveSprite: 0 });
label(chip + "/Body/Count", "x1", { pos: [0, -40], rect_size: [110, 34], size: 24, min: 16, alignment: 5 });

// Text alpha would leave the outline behind, so the hint fades through its own group.
b.empty("ScreenRoot/Stage/HintGroup", { pos: [0, -478], rect_size: [900, 48] });
canvas("ScreenRoot/Stage/HintGroup");
label("ScreenRoot/Stage/HintGroup/Hint", "화면을 터치하면 닫힙니다", { rect_size: [900, 48], size: 26, min: 20, alignment: 4 });
require("./patch_skill_stone_icons.cjs").applySkillStoneIcons(b);

b.write(FILE, {
  lint: true, strict: true,
  bind: {
    mlua: MLUA,
    props: {
      ScreenRoot: "ScreenRoot", Dim: "ScreenRoot/Dim", ScreenFlash: "ScreenRoot/ScreenFlash", Stage: "ScreenRoot/Stage",
      Burst: "ScreenRoot/Stage/Burst", Band: "ScreenRoot/Stage/Band", Flash: "ScreenRoot/Stage/Flash",
      Particle: "ScreenRoot/Stage/Particle", Ribbon: "ScreenRoot/Stage/Ribbon", TitleText: "ScreenRoot/Stage/Ribbon/Title",
      SubtitleGroup: "ScreenRoot/Stage/SubtitleGroup", BossNameText: "ScreenRoot/Stage/SubtitleGroup/BossName",
      Board: "ScreenRoot/Stage/Board", BoardTitleText: "ScreenRoot/Stage/Board/Header", Rows: "ScreenRoot/Stage/Board/Rows",
      RowTemplate: row, BreakdownGroup: "ScreenRoot/Stage/BreakdownGroup",
      BreakdownText: "ScreenRoot/Stage/BreakdownGroup/Breakdown", RewardsGroup: "ScreenRoot/Stage/RewardsGroup",
      RewardsTitleText: "ScreenRoot/Stage/RewardsGroup/Title", Rewards: "ScreenRoot/Stage/RewardsGroup/Rewards",
      RewardTemplate: chip, EmptyRewardText: "ScreenRoot/Stage/RewardsGroup/Empty",
      HintGroup: "ScreenRoot/Stage/HintGroup", HintText: "ScreenRoot/Stage/HintGroup/Hint",
    },
  },
});
console.log(JSON.stringify({ output: "ui/BossVictoryUI", entities: b.listEntities().length }));
