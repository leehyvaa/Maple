/**
 * UI layout correction plan — patch only, preserve UUIDs.
 * Run: node tools/msw/migrations/ui_layout_correction.cjs
 */
const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const ui = (name) => path.join(ROOT, "ui", name);

function rel(full, file) {
  return full.replace(new RegExp("^/ui/" + file + "/"), "");
}

function findByName(b, name, file) {
  const hit = b.listEntities().find((e) => e.name === name);
  if (!hit) {
    console.warn("  missing:", name);
    return null;
  }
  return rel(hit.path, file);
}

function patchNamed(b, file, name, opts) {
  const p = findByName(b, name, file);
  if (!p) return;
  b.patch(p, { anchor: "middle-center", ...opts });
  console.log("  patch", name, opts.pos || "", opts.rect_size || "");
}

function fixMaintenance() {
  console.log("\n== ExpeditionMaintenanceUI GrowthItemsTab ==");
  const file = "ExpeditionMaintenanceUI";
  const b = UIBuilder.read(ui(`${file}.ui`));
  const growth = "ScreenRoot/Window/GrowthItemsTab";
  if (!b.find(growth)) {
    console.warn("  GrowthItemsTab missing");
    return;
  }
  b.patch(growth, { anchor: "middle-center", pos: [0, -15], rect_size: [1660, 730] });
  if (b.find(`${growth}/Title`)) {
    b.patch(`${growth}/Title`, { anchor: "middle-center", pos: [220, -40], rect_size: [900, 52] });
  }
  const scroll = `${growth}/GrowthItemScroll`;
  if (b.find(scroll)) {
    b.patch(scroll, { anchor: "middle-center", pos: [220, 85], rect_size: [1280, 390] });
    // Type=Grid(2), FixedColumnCount(1), ConstraintCount=5, Cell 240x96, spacing 16, padding 8
    b.patchComponent(scroll, "MOD.Core.ScrollLayoutGroupComponent", {
      Type: 2,
      CellSize: { x: 240, y: 96 },
      GridSpacing: { x: 16, y: 16 },
      Constraint: 1,
      ConstraintCount: 5,
      Padding: { left: 8, right: 8, top: 8, bottom: 8 },
      StartCorner: 0,
      StartAxis: 0,
      UseScroll: true,
      ChildAlignment: 0,
      GridChildAlignment: 0,
    });
    console.log("  GrowthItemScroll -> grid 5-col @ +220,+85 1280x390");
  }
  const usePanel = `${growth}/UsePanel`;
  if (b.find(usePanel)) {
    b.patch(usePanel, { anchor: "middle-center", pos: [220, -240], rect_size: [1280, 240] });
  }
  if (b.find(`${usePanel}/UseDetailText`)) {
    b.patch(`${usePanel}/UseDetailText`, {
      anchor: "middle-center",
      pos: [-270, 20],
      rect_size: [700, 160],
    });
  }
  if (b.find(`${usePanel}/UseActionButton`)) {
    b.patch(`${usePanel}/UseActionButton`, {
      anchor: "middle-center",
      pos: [450, 0],
      rect_size: [300, 96],
    });
  }
  b.write(ui(`${file}.ui`), { lint: true, strict: false });
}

function fixHeadquarters() {
  console.log("\n== HeadquartersUI HOME ==");
  const file = "HeadquartersUI";
  const b = UIBuilder.read(ui(`${file}.ui`));

  // Dock sprite under HOME
  const dock = b.listEntities().find((e) => e.name === "Dock" || e.path.endsWith("/HOME/Dock"));
  if (dock) {
    b.patch(rel(dock.path, file), { anchor: "middle-center", pos: [0, -300], rect_size: [1600, 120] });
    console.log("  Dock", dock.path);
  } else {
    // Some projects name the dock sprite differently — search by size near bottom
    const candidates = b.listEntities().filter((e) => /Dock|dock|BottomBar|HomeDock/i.test(e.name));
    console.warn("  Dock not found; candidates:", candidates.map((c) => c.name).join(", ") || "(none)");
  }

  patchNamed(b, file, "ScoutButton", { pos: [405, -300], rect_size: [245, 100] });
  patchNamed(b, file, "MailboxButton", { pos: [560, -107], rect_size: [420, 88] });
  patchNamed(b, file, "AllianceButton", { pos: [450, 99], rect_size: [200, 88] });
  patchNamed(b, file, "ChampionsButton", { pos: [670, 99], rect_size: [200, 88] });
  patchNamed(b, file, "HistoryButton", { pos: [450, -5], rect_size: [200, 88] });
  patchNamed(b, file, "OperationsButton", { pos: [670, -5], rect_size: [200, 88] });

  // FacilityPanel local title/hint
  const title = b.listEntities().find((e) => e.name === "Title" && /FacilityPanel/.test(e.path));
  const hint = b.listEntities().find((e) => e.name === "Hint" && /FacilityPanel/.test(e.path));
  if (title) {
    b.patch(rel(title.path, file), { anchor: "middle-center", pos: [0, 170], rect_size: [420, 48] });
    console.log("  FacilityPanel/Title");
  }
  if (hint) {
    b.patch(rel(hint.path, file), { anchor: "middle-center", pos: [0, 118], rect_size: [420, 42] });
    console.log("  FacilityPanel/Hint");
  }

  // Ensure main dock row stays uniform if present
  const dockRow = [
    ["ManagementButton", -675],
    ["ManualButton", -405],
    ["TransferMarketButton", -135],
    ["ShopButton", 135],
    ["ConvenienceButton", 675],
  ];
  for (const [name, x] of dockRow) {
    const e = b.listEntities().find((ent) => ent.name === name);
    if (e) b.patch(rel(e.path, file), { anchor: "middle-center", pos: [x, -300], rect_size: [245, 100] });
  }

  b.write(ui(`${file}.ui`), { lint: true, strict: false });
}

function fixTransferMarket() {
  console.log("\n== TransferMarketUI ==");
  const file = "TransferMarketUI";
  const b = UIBuilder.read(ui(`${file}.ui`));

  b.patch("ScreenRoot/Window", { anchor: "middle-center", pos: [0, -20], rect_size: [1760, 920] });
  if (b.find("ScreenRoot/Window/Title")) {
    b.patch("ScreenRoot/Window/Title", { anchor: "middle-center", pos: [0, -48], rect_size: [900, 64] });
  }
  patchNamed(b, file, "RefreshButton", { pos: [-640, -48], rect_size: [200, 64] });
  patchNamed(b, file, "BalanceText", { pos: [550, -48], rect_size: [340, 48] });
  patchNamed(b, file, "StatusText", { pos: [0, -440], rect_size: [1120, 44] });

  b.patch("ScreenRoot/Window/ListPanel", { anchor: "middle-center", pos: [-435, 20], rect_size: [830, 700] });
  b.patch("ScreenRoot/Window/DetailPanel", { anchor: "middle-center", pos: [445, 20], rect_size: [830, 700] });

  // ListPanel Header (entity named Header under ListPanel)
  const listHeader = b.listEntities().find((e) => e.name === "Header" && /ListPanel/.test(e.path));
  if (listHeader) {
    b.patch(rel(listHeader.path, file), { anchor: "middle-center", pos: [0, 316], rect_size: [650, 44] });
  }
  if (b.find("ScreenRoot/Window/ListPanel/ColumnHeader")) {
    b.patch("ScreenRoot/Window/ListPanel/ColumnHeader", {
      anchor: "middle-center",
      pos: [0, 272],
      rect_size: [800, 40],
    });
  }
  const rowYs = [222, 152, 82, 12, -58, -128, -198, -268];
  for (let i = 0; i < 8; i++) {
    const p = `ScreenRoot/Window/ListPanel/ListingRow${i + 1}`;
    if (b.find(p)) {
      b.patch(p, { anchor: "middle-center", pos: [0, rowYs[i]], rect_size: [800, 64] });
    }
  }
  b.patch("ScreenRoot/Window/ListPanel/PreviousButton", {
    anchor: "middle-center",
    pos: [-160, -318],
    rect_size: [150, 56],
  });
  b.patch("ScreenRoot/Window/ListPanel/PageText", {
    anchor: "middle-center",
    pos: [0, -316],
    rect_size: [200, 44],
  });
  b.patch("ScreenRoot/Window/ListPanel/NextButton", {
    anchor: "middle-center",
    pos: [160, -318],
    rect_size: [150, 56],
  });

  const detail = "ScreenRoot/Window/DetailPanel";
  const detailPatches = [
    ["Header", [0, 300], [750, 52]],
    ["PolicyText", [0, 228], [750, 64]],
    ["DetailText", [0, 30], [750, 290]],
    ["BidMinusButton", [-214, -180], [96, 88]],
    ["BidText", [0, -180], [300, 88]],
    ["BidPlusButton", [214, -180], [96, 88]],
    ["BidButton", [0, -292], [400, 88]],
  ];
  for (const [name, pos, size] of detailPatches) {
    const p = `${detail}/${name}`;
    if (b.find(p)) b.patch(p, { anchor: "middle-center", pos, rect_size: size });
  }

  b.write(ui(`${file}.ui`), { lint: true, strict: false });
}

function fixFacility() {
  console.log("\n== FacilityManagementUI ==");
  const file = "FacilityManagementUI";
  const b = UIBuilder.read(ui(`${file}.ui`));

  b.patch("ScreenRoot/Window", { anchor: "middle-center", pos: [0, -20], rect_size: [1760, 920] });
  if (b.find("ScreenRoot/Window/CloseButton")) {
    b.patch("ScreenRoot/Window/CloseButton", {
      anchor: "top-right",
      pos: [-44, -48],
      rect_size: [88, 88],
    });
  }
  if (b.find("ScreenRoot/Window/StatusText")) {
    b.patch("ScreenRoot/Window/StatusText", {
      anchor: "middle-center",
      pos: [0, -440],
      rect_size: [1240, 44],
    });
  }

  // FacilityPanel
  const facPanel = b.listEntities().find((e) => e.name === "FacilityPanel");
  if (facPanel) {
    b.patch(rel(facPanel.path, file), { anchor: "middle-center", pos: [-420, 0], rect_size: [800, 740] });
  }
  const facHeader = b.listEntities().find((e) => e.name === "Header" && /FacilityPanel/.test(e.path));
  if (facHeader) {
    b.patch(rel(facHeader.path, file), { anchor: "middle-center", pos: [0, 330], rect_size: [700, 52] });
  }
  patchNamed(b, file, "FacilityText", { pos: [0, 185], rect_size: [720, 200] });
  patchNamed(b, file, "AcademyUpgradeButton", { pos: [0, 25], rect_size: [640, 96] });
  patchNamed(b, file, "ClinicUpgradeButton", { pos: [0, -85], rect_size: [640, 96] });
  patchNamed(b, file, "ScoutUpgradeButton", { pos: [0, -195], rect_size: [640, 96] });
  patchNamed(b, file, "PromotionSpeedButton", { pos: [0, -305], rect_size: [640, 80] });

  // JobPanel
  const jobPanel = b.listEntities().find((e) => e.name === "JobPanel");
  if (jobPanel) {
    b.patch(rel(jobPanel.path, file), { anchor: "middle-center", pos: [445, 0], rect_size: [830, 780] });
  }
  const jobHeader = b.listEntities().find((e) => e.name === "Header" && /JobPanel/.test(e.path));
  if (jobHeader) {
    b.patch(rel(jobHeader.path, file), { anchor: "middle-center", pos: [0, 340], rect_size: [460, 52] });
  }
  patchNamed(b, file, "SelectedText", { pos: [0, 288], rect_size: [700, 44] });
  patchNamed(b, file, "JobText", { pos: [0, 244], rect_size: [700, 40] });

  const grid = [
    ["SelectCharacterButton", -190, 150],
    ["ScoutJobButton", 190, 150],
    ["HealJobButton", -190, 62],
    ["TrainJobButton", 190, 62],
    ["PromoteJobButton", -190, -26],
    ["ReleaseButton", 190, -26],
    ["RetireButton", -190, -114],
    ["RefreshButton", 190, -114],
    ["ClaimButton", -190, -202],
    ["CancelButton", 190, -202],
    ["AssignButton", -190, -290],
    ["UnassignButton", 190, -290],
  ];
  for (const [name, x, y] of grid) {
    patchNamed(b, file, name, { pos: [x, y], rect_size: [340, 72] });
  }

  b.write(ui(`${file}.ui`), { lint: true, strict: false });
}

fixMaintenance();
fixHeadquarters();
fixTransferMarket();
fixFacility();
console.log("\nLayout correction done.");
