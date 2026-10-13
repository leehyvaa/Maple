"use strict";
// Battle placement / combat board without its panel chrome (2026-10-13).
// The board used to sit in a framed panel with a big "전투 배치" title and a guide line under it that
// PlacementCombatPresenterLogic rewrote during combat. Both texts and the frame sprite are gone; the arena
// floor (GridSurface/ArenaViewport) is fitted over the whole screen at runtime by
// DungeonThemePresentationLogic.FitArena. The guide entity stays (disabled) because the presenter still writes
// its text; disabled writes are harmless and keep old callers valid.
// Usage: node tools/msw/builders/patch_battle_board_fullscreen.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionPresentationUI" + ".ui");
const BOARD = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame";
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const b = UIBuilder.read(FILE);

b.patch(`${BOARD}/Title`, { enable: false });
b.patch(`${BOARD}/Guide`, { enable: false });
b.setComponentEnabled(BOARD, SPRITE, false);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionPresentationUI", disabled: ["Title", "Guide", "BoardFrame sprite"] }));
