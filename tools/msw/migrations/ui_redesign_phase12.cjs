/**
 * Phase 1+2 — critical layout bugs + standard window tokens.
 * Run: node tools/msw/migrations/ui_redesign_phase12.cjs
 */
const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const ui = (name) => path.join(ROOT, "ui", name);

function patchPosSize(b, name, pos, size, extra = {}) {
  const found = b.find(name);
  if (!found) {
    console.warn("  skip missing:", name);
    return b;
  }
  return b.patch(name, { pos, rect_size: size, ...extra });
}

function standardizeWindow(b, opts = {}) {
  const winPos = opts.winPos || [0, -20];
  const winSize = opts.winSize || [1760, 920];
  // ScreenRoot stretch full
  if (b.find("ScreenRoot")) {
    b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  }
  if (b.find("Dim")) {
    b.patch("Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  } else if (b.find("ScreenRoot/Dim")) {
    b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  }
  if (b.find("Window") || b.find("ScreenRoot/Window")) {
    const winName = b.find("ScreenRoot/Window") ? "ScreenRoot/Window" : "Window";
    b.patch(winName, { pos: winPos, rect_size: winSize, anchor: "middle-center" });
  }
  return b;
}

function runMaintenance() {
  console.log("\n== ExpeditionMaintenanceUI ==");
  const b = UIBuilder.read(ui("ExpeditionMaintenanceUI.ui"));
  standardizeWindow(b);
  // Title away from button row
  if (b.find("GrowthItemsTab/Title") || b.listEntities().some((e) => e.path && e.path.includes("GrowthItems") && e.name === "Title")) {
    const titles = b.listEntities().filter((e) => e.path && e.path.includes("GrowthItemsTab") && e.name === "Title");
    for (const t of titles) {
      const rel = t.path.replace(/^\/ui\/ExpeditionMaintenanceUI\//, "");
      b.patch(rel, { pos: [0, -40], rect_size: [900, 52] });
    }
  }
  // GrowthItemsTab enlarge
  const growth = b.listEntities().find((e) => e.name === "GrowthItemsTab");
  if (growth) {
    const rel = growth.path.replace(/^\/ui\/ExpeditionMaintenanceUI\//, "");
    b.patch(rel, { pos: [0, -15], rect_size: [1660, 730] });
  }
  b.write(ui("ExpeditionMaintenanceUI.ui"));
  console.log("  written");
}

function runTransferMarket() {
  console.log("\n== TransferMarketUI ==");
  const b = UIBuilder.read(ui("TransferMarketUI.ui"));
  standardizeWindow(b);
  // Fix pagination overlap
  const ents = b.listEntities();
  const prev = ents.find((e) => e.name === "PreviousButton");
  const next = ents.find((e) => e.name === "NextButton");
  const page = ents.find((e) => e.name === "PageText");
  const bidText = ents.find((e) => e.name === "BidText");
  // ListPanel local coords: keep pagination inside panel half-height (~325).
  if (prev) b.patch(prev.path.replace(/^\/ui\/TransferMarketUI\//, ""), { pos: [-160, -280], rect_size: [150, 80] });
  if (next) b.patch(next.path.replace(/^\/ui\/TransferMarketUI\//, ""), { pos: [160, -280], rect_size: [150, 80] });
  if (page) b.patch(page.path.replace(/^\/ui\/TransferMarketUI\//, ""), { pos: [0, -278], rect_size: [200, 56] });
  if (bidText) b.patch(bidText.path.replace(/^\/ui\/TransferMarketUI\//, ""), { pos: [0, -300], rect_size: [720, 48] });
  // Enlarge ListPanel / DetailPanel for standard window
  const list = ents.find((e) => e.name === "ListPanel");
  const detail = ents.find((e) => e.name === "DetailPanel");
  if (list) b.patch(list.path.replace(/^\/ui\/TransferMarketUI\//, ""), { pos: [-435, -5], rect_size: [830, 740] });
  if (detail) b.patch(detail.path.replace(/^\/ui\/TransferMarketUI\//, ""), { pos: [445, -5], rect_size: [830, 740] });
  b.write(ui("TransferMarketUI.ui"), { lint: true, strict: false });
  console.log("  written");
}

function runFacility() {
  console.log("\n== FacilityManagementUI ==");
  const b = UIBuilder.read(ui("FacilityManagementUI.ui"));
  standardizeWindow(b);
  const ents = b.listEntities();
  const sel = ents.find((e) => e.name === "SelectedText");
  const job = ents.find((e) => e.name === "JobText");
  if (sel) b.patch(sel.path.replace(/^\/ui\/FacilityManagementUI\//, ""), { pos: [0, -105], rect_size: [700, 44] });
  if (job) b.patch(job.path.replace(/^\/ui\/FacilityManagementUI\//, ""), { pos: [0, -160], rect_size: [700, 48] });
  b.write(ui("FacilityManagementUI.ui"));
  console.log("  written");
}

function runCharacterDetail() {
  console.log("\n== CharacterDetailUI ==");
  const b = UIBuilder.read(ui("CharacterDetailUI.ui"));
  standardizeWindow(b);
  const ents = b.listEntities();
  const instant = ents.find((e) => e.name === "InstantScoutButton");
  const instrCycle = ents.find((e) => e.name === "InstructorCycleButton");
  const instrConfirm = ents.find((e) => e.name === "InstructorConfirmButton");
  // Move into visible AcquirePanel region under Right column
  if (instant) b.patch(instant.path.replace(/^\/ui\/CharacterDetailUI\//, ""), { pos: [555, -420], rect_size: [390, 76] });
  if (instrCycle) b.patch(instrCycle.path.replace(/^\/ui\/CharacterDetailUI\//, ""), { pos: [450, -340], rect_size: [195, 68] });
  if (instrConfirm) b.patch(instrConfirm.path.replace(/^\/ui\/CharacterDetailUI\//, ""), { pos: [660, -340], rect_size: [195, 68] });
  b.write(ui("CharacterDetailUI.ui"));
  console.log("  written");
}

function runHeadquarters() {
  console.log("\n== HeadquartersUI ==");
  const b = UIBuilder.read(ui("HeadquartersUI.ui"));
  standardizeWindow(b);
  const ents = b.listEntities();
  const win = ents.find((e) => e.name === "Window");
  if (win) b.patch("ScreenRoot/Window", { pos: [0, -20], rect_size: [1760, 920] });
  const header = ents.find((e) => e.name === "HeaderText");
  const resource = ents.find((e) => e.name === "ResourceHudText");
  const state = ents.find((e) => e.name === "StateText");
  const content = ents.find((e) => e.name === "ContentRoot");
  if (header) b.patch(header.path.replace(/^\/ui\/HeadquartersUI\//, ""), { pos: [0, -48], rect_size: [1200, 64] });
  if (resource) b.patch(resource.path.replace(/^\/ui\/HeadquartersUI\//, ""), { pos: [-230, -46], rect_size: [700, 48], anchor: "top-right" });
  if (state) b.patch(state.path.replace(/^\/ui\/HeadquartersUI\//, ""), { pos: [260, -46], rect_size: [400, 56], anchor: "top-left" });
  if (content) b.patch(content.path.replace(/^\/ui\/HeadquartersUI\//, ""), { pos: [0, -15], rect_size: [1660, 730] });
  // Dock buttons uniform — find HOME dock buttons by common names
  const dockNames = ["ManagementButton", "ManualButton", "TransferMarketButton", "ShopButton", "MailboxButton", "ConvenienceButton"];
  const dockXs = [-675, -405, -135, 135, 405, 675];
  let di = 0;
  for (const name of dockNames) {
    const e = ents.find((x) => x.name === name);
    if (e && di < dockXs.length) {
      b.patch(e.path.replace(/^\/ui\/HeadquartersUI\//, ""), { pos: [dockXs[di], -300], rect_size: [245, 100] });
      di += 1;
    }
  }
  const aux = ["AllianceButton", "ChampionsButton", "HistoryButton", "OperationsButton"];
  const auxXs = [-360, -180, 0, 180];
  for (let i = 0; i < aux.length; i++) {
    const e = ents.find((x) => x.name === aux[i]);
    if (e) b.patch(e.path.replace(/^\/ui\/HeadquartersUI\//, ""), { pos: [auxXs[i], -165], rect_size: [160, 88] });
  }
  // Mailbox may already be in dock; if separate keep at +360
  const mailboxAux = ents.find((x) => x.name === "MailboxButton" && di > 0);
  b.write(ui("HeadquartersUI.ui"));
  console.log("  written");
}

runMaintenance();
runTransferMarket();
runFacility();
runCharacterDetail();
runHeadquarters();
console.log("\nPhase 1+2 done.");
