/**
 * Fix ui_lint L013 off-canvas errors from phase34.
 * Run: node tools/msw/migrations/ui_redesign_lint_fix.cjs
 */
const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const ROOT = path.resolve(__dirname, "../../..");
const ui = (name) => path.join(ROOT, "ui", name);

function rel(full, file) {
  return full.replace(new RegExp("^/ui/" + file + "/"), "");
}

function fixTransferMarket() {
  console.log("\n== TransferMarket lint fix ==");
  const b = UIBuilder.read(ui("TransferMarketUI.ui"));
  // Lift list panel so bottom pagination stays on canvas.
  b.patch("ScreenRoot/Window/ListPanel", { pos: [-435, 30], rect_size: [830, 680] });
  b.patch("ScreenRoot/Window/DetailPanel", { pos: [445, 30], rect_size: [830, 680] });
  // Tighter rows + pagination inside ±340 local.
  const ys = [250, 180, 110, 40, -30, -100, -170, -240];
  for (let i = 0; i < 8; i++) {
    b.patch(`ScreenRoot/Window/ListPanel/ListingRow${i + 1}`, { pos: [0, ys[i]], rect_size: [800, 64] });
  }
  if (b.find("ScreenRoot/Window/ListPanel/ColumnHeader")) {
    b.patch("ScreenRoot/Window/ListPanel/ColumnHeader", { pos: [0, 305], rect_size: [800, 36] });
  }
  b.patch("ScreenRoot/Window/ListPanel/PreviousButton", { pos: [-160, -300], rect_size: [150, 64] });
  b.patch("ScreenRoot/Window/ListPanel/NextButton", { pos: [160, -300], rect_size: [150, 64] });
  b.patch("ScreenRoot/Window/ListPanel/PageText", { pos: [0, -298], rect_size: [200, 48] });
  b.patch("ScreenRoot/Window/DetailPanel/BidMinusButton", { pos: [-290, -220], rect_size: [96, 72] });
  b.patch("ScreenRoot/Window/DetailPanel/BidPlusButton", { pos: [170, -220], rect_size: [96, 72] });
  b.patch("ScreenRoot/Window/DetailPanel/BidText", { pos: [-60, -220], rect_size: [280, 72] });
  b.patch("ScreenRoot/Window/DetailPanel/BidButton", { pos: [0, -300], rect_size: [340, 80] });
  b.write(ui("TransferMarketUI.ui"), { lint: true, strict: false });
}

function fixGrowthItems() {
  console.log("\n== GrowthItems lint fix ==");
  const b = UIBuilder.read(ui("ExpeditionMaintenanceUI.ui"));
  const growthPath = "ScreenRoot/Window/GrowthItemsTab";
  // Remove parked legacy controls instead of parking off-canvas.
  const legacy = [
    "SkillStoneButton",
    "FragmentExchangeButton",
    "EngravingButton",
    "AwakeningButton",
    "InjuryRemedyButton",
    "GrowthItemsInventoryText",
    "GrowthItemsDetailText",
  ];
  for (const name of legacy) {
    const p = `${growthPath}/${name}`;
    if (b.find(p)) {
      b.remove(p);
      console.log("  removed", name);
    }
  }
  b.write(ui("ExpeditionMaintenanceUI.ui"), { lint: true, strict: false });
}

function fixFacility() {
  console.log("\n== Facility lint fix ==");
  const b = UIBuilder.read(ui("FacilityManagementUI.ui"));
  // Enlarge job panel and compress action grid into safe local Y.
  if (b.find("ScreenRoot/Window/JobPanel")) {
    b.patch("ScreenRoot/Window/JobPanel", { pos: [445, 10], rect_size: [830, 780] });
  }
  const ents = b.listEntities();
  const grid = [
    ["SelectCharacterButton", -190, -200],
    ["ScoutJobButton", 190, -200],
    ["HealJobButton", -190, -280],
    ["TrainJobButton", 190, -280],
    ["PromoteJobButton", -190, -360],
    ["ReleaseButton", 190, -360],
    ["RetireButton", -190, -440],
    ["RefreshButton", 190, -440],
    ["ClaimButton", -190, -520],
    ["CancelButton", 190, -520],
    ["AssignButton", -190, -600],
    ["UnassignButton", 190, -600],
  ];
  for (const [name, x, y] of grid) {
    const e = ents.find((ent) => ent.name === name);
    if (e) b.patch(rel(e.path, "FacilityManagementUI"), { pos: [x, y], rect_size: [340, 72] });
  }
  b.write(ui("FacilityManagementUI.ui"), { lint: true, strict: false });
}

function fixCharacterDetail() {
  console.log("\n== CharacterDetail lint fix ==");
  const b = UIBuilder.read(ui("CharacterDetailUI.ui"));
  // Keep acquire controls inside Right panel local bounds.
  const ents = b.listEntities();
  const map = {
    InstantScoutButton: [0, -300, 390, 72],
    InstructorCycleButton: [-105, -210, 195, 64],
    InstructorConfirmButton: [105, -210, 195, 64],
  };
  for (const [name, [x, y, w, h]] of Object.entries(map)) {
    const e = ents.find((ent) => ent.name === name);
    if (!e) continue;
    // Prefer parenting under Right if path already there; patch local coords.
    b.patch(rel(e.path, "CharacterDetailUI"), { pos: [x, y], rect_size: [w, h] });
  }
  b.write(ui("CharacterDetailUI.ui"), { lint: true, strict: false });
}

fixTransferMarket();
fixGrowthItems();
fixFacility();
fixCharacterDetail();
console.log("\nLint fixes done.");
