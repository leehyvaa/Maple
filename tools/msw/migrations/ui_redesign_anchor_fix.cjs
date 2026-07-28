/**
 * Force middle-center anchors on controls still stuck on legacy bottom-left.
 * Run: node tools/msw/migrations/ui_redesign_anchor_fix.cjs
 */
const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const ROOT = path.resolve(__dirname, "../../..");
const ui = (name) => path.join(ROOT, "ui", name);
function rel(full, file) {
  return full.replace(new RegExp("^/ui/" + file + "/"), "");
}

function fixMarket() {
  console.log("\n== TransferMarket anchors ==");
  const b = UIBuilder.read(ui("TransferMarketUI.ui"));
  b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  b.patch("ScreenRoot/Window", { anchor: "middle-center", pos: [0, -20], rect_size: [1760, 920] });
  b.patch("ScreenRoot/Window/ListPanel", { anchor: "middle-center", pos: [-435, 20], rect_size: [830, 700] });
  b.patch("ScreenRoot/Window/DetailPanel", { anchor: "middle-center", pos: [445, 20], rect_size: [830, 700] });
  const ys = [260, 190, 120, 50, -20, -90, -160, -230];
  for (let i = 0; i < 8; i++) {
    b.patch(`ScreenRoot/Window/ListPanel/ListingRow${i + 1}`, {
      anchor: "middle-center",
      pos: [0, ys[i]],
      rect_size: [800, 64],
    });
  }
  b.patch("ScreenRoot/Window/ListPanel/ColumnHeader", {
    anchor: "middle-center",
    pos: [0, 310],
    rect_size: [800, 36],
  });
  b.patch("ScreenRoot/Window/ListPanel/PreviousButton", {
    anchor: "middle-center",
    pos: [-160, -300],
    rect_size: [150, 64],
  });
  b.patch("ScreenRoot/Window/ListPanel/NextButton", {
    anchor: "middle-center",
    pos: [160, -300],
    rect_size: [150, 64],
  });
  b.patch("ScreenRoot/Window/ListPanel/PageText", {
    anchor: "middle-center",
    pos: [0, -298],
    rect_size: [200, 48],
  });
  for (const [n, pos, size] of [
    ["Header", [0, -40], [750, 52]],
    ["PolicyText", [0, 40], [750, 80]],
    ["DetailText", [0, -80], [750, 200]],
    ["BidMinusButton", [-290, -220], [96, 72]],
    ["BidPlusButton", [170, -220], [96, 72]],
    ["BidText", [-60, -220], [280, 72]],
    ["BidButton", [0, -300], [340, 80]],
  ]) {
    const p = `ScreenRoot/Window/DetailPanel/${n}`;
    if (b.find(p)) b.patch(p, { anchor: "middle-center", pos, rect_size: size });
  }
  b.write(ui("TransferMarketUI.ui"), { lint: true, strict: false });
}

function fixFacility() {
  console.log("\n== Facility anchors ==");
  const b = UIBuilder.read(ui("FacilityManagementUI.ui"));
  b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  if (b.find("ScreenRoot/Dim")) b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  b.patch("ScreenRoot/Window", { anchor: "middle-center", pos: [0, -20], rect_size: [1760, 920] });
  if (b.find("ScreenRoot/Window/JobPanel")) {
    b.patch("ScreenRoot/Window/JobPanel", { anchor: "middle-center", pos: [445, 40], rect_size: [830, 760] });
  }
  const ents = b.listEntities();
  const grid = [
    ["SelectedText", 0, -80, 700, 40],
    ["JobText", 0, -125, 700, 40],
    ["SelectCharacterButton", -190, -180, 340, 64],
    ["ScoutJobButton", 190, -180, 340, 64],
    ["HealJobButton", -190, -250, 340, 64],
    ["TrainJobButton", 190, -250, 340, 64],
    ["PromoteJobButton", -190, -320, 340, 64],
    ["ReleaseButton", 190, -320, 340, 64],
    ["RetireButton", -190, -390, 340, 64],
    ["RefreshButton", 190, -390, 340, 64],
    ["ClaimButton", -190, -460, 340, 64],
    ["CancelButton", 190, -460, 340, 64],
    ["AssignButton", -190, -530, 340, 64],
    ["UnassignButton", 190, -530, 340, 64],
  ];
  for (const [name, x, y, w, h] of grid) {
    const e = ents.find((ent) => ent.name === name);
    if (e) b.patch(rel(e.path, "FacilityManagementUI"), { anchor: "middle-center", pos: [x, y], rect_size: [w, h] });
  }
  b.write(ui("FacilityManagementUI.ui"), { lint: true, strict: false });
}

fixMarket();
fixFacility();
console.log("\nAnchor fixes done.");
