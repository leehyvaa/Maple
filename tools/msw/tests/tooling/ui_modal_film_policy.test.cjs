"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { inspect, applyModalFilmPolicy, DIM_RUID, FILM, STRIP_FILM } = require("../../builders/lib/ui_modal_film_policy.cjs");
const blue = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const S = "MOD.Core.SpriteGUIRendererComponent";
const root = path.resolve(__dirname, "../../../..");
const skin = blue.assets.find(a => a.id === "button-secondary").ruid;
const quiet = fn => { const log = console.log; console.log = () => {}; try { return fn(); } finally { console.log = log; } };

test("opaque skin art on a modal backdrop becomes the translucent dim film", () => {
  const b = new UIBuilder("FilmFixture");
  b.empty("Window", { rect_size: [1920, 1080] });
  b.button("Window/DetailDim", "", { rect_size: [1920, 1080], image_ruid: skin, bg_color: "#FFFFFF" });
  b.empty("Window/Card", { rect_size: [400, 300] });
  b.sprite("Window/Card/DismissOutsideLeft", { rect_size: [4000, 8000], image_ruid: skin, color: "#FFFFFF", raycast: true });
  b.button("Window/Ordinary", "보통", { rect_size: [200, 88], image_ruid: skin, bg_color: "#FFFFFF" });
  // An authored translucent dim stays untouched.
  b.sprite("Window/AuthoredDim", { rect_size: [1920, 1080], color: { r: 0, g: 0, b: 0, a: 0.6 }, raycast: true });
  const found = inspect(b).map(x => x.path);
  assert.deepEqual(found.sort(), ["/ui/FilmFixture/Window/DetailDim"]);
  quiet(() => applyModalFilmPolicy(b));
  const dim = b.getComponent("Window/DetailDim", S);
  assert.equal(dim.ImageRUID.DataId, DIM_RUID);
  assert.equal(dim.Type, 1);
  assert.equal(dim.FillCenter, true);
  assert.equal(dim.RaycastTarget, true);
  assert.deepEqual(dim.Color, FILM);
  assert.ok(FILM.a > 0 && FILM.a < 1 && STRIP_FILM.a > 0 && STRIP_FILM.a < 1);
  assert.equal(b.getComponent("Window/Ordinary", S).ImageRUID.DataId, skin, "ordinary buttons keep their skin");
  assert.equal(b.getComponent("Window/AuthoredDim", S).Color.a, 0.6);
});

test("authored M windows and their sub-popups carry no opaque backdrop", () => {
  for (const name of ["ExpeditionMaintenanceUI", "FacilityManagementUI", "MagicEngravingUI", "OperationsAdminUI",
    "MailboxUI", "LiveOpsEventBoardUI", "QuestAchievementUI", "SupportInquiryUI", "ExpeditionProfileUI",
    "AutoExplorationUI", "CombatReportUI", "RuleCodexUI", "OperatorCommandConsoleUI", "HeadquartersUI"]) {
    const file = path.join(root, "ui", name + ".ui");
    if (!fs.existsSync(file)) continue;
    const b = quiet(() => UIBuilder.read(file));
    assert.deepEqual(inspect(b), [], name + " has an opaque modal backdrop");
  }
});
