/**
 * Phase 3+4 — Growth consumable scroll slots + Transfer market row list.
 * Run: node tools/msw/migrations/ui_redesign_phase34.cjs
 */
const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const ROOT = path.resolve(__dirname, "../../..");
const ui = (name) => path.join(ROOT, "ui", name);

function rel(full, file) {
  return full.replace(new RegExp("^/ui/" + file + "/"), "");
}

function redesignTransferMarket() {
  console.log("\n== TransferMarketUI Phase4 ==");
  const b = UIBuilder.read(ui("TransferMarketUI.ui"));
  b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  b.patch("ScreenRoot/Window", { pos: [0, -20], rect_size: [1760, 920], anchor: "middle-center" });
  b.patch("ScreenRoot/Window/Title", { pos: [0, -48], rect_size: [1200, 64] });
  b.patch("ScreenRoot/Window/CloseButton", { pos: [-44, -48], rect_size: [88, 88], anchor: "top-right" });
  b.patch("ScreenRoot/Window/ListPanel", { pos: [-435, -5], rect_size: [830, 740] });
  b.patch("ScreenRoot/Window/DetailPanel", { pos: [445, -5], rect_size: [830, 740] });

  // Remove old listing boxes
  for (let i = 1; i <= 6; i++) {
    const name = `ScreenRoot/Window/ListPanel/ListingButton${i}`;
    if (b.find(name)) b.remove(name);
  }

  // Column header
  b.text("ScreenRoot/Window/ListPanel/ColumnHeader",
    "구분  이름        Lv  힘 민 지 체 감 운  전투력  현재가  시간",
    { pos: [0, 330], rect_size: [800, 40], size: 18, color: "#FFE8B0", bold: true, alignment: 3 });

  // 8 listing rows
  const ys = [270, 190, 110, 30, -50, -130, -210, -290];
  for (let i = 0; i < 8; i++) {
    const n = i + 1;
    b.button(`ScreenRoot/Window/ListPanel/ListingRow${n}`, `행 ${n}`, {
      pos: [0, ys[i]],
      rect_size: [800, 72],
      font_size: 18,
      color: "#111827",
      bg_color: { r: 0.92, g: 0.88, b: 0.78, a: 0.95 },
    });
  }

  // Keep pagination inside ListPanel half-height (740/2=370): center y=-320, h=72 → bottom -356.
  b.patch("ScreenRoot/Window/ListPanel/PreviousButton", { pos: [-160, -320], rect_size: [150, 72] });
  b.patch("ScreenRoot/Window/ListPanel/NextButton", { pos: [160, -320], rect_size: [150, 72] });
  b.patch("ScreenRoot/Window/ListPanel/PageText", { pos: [0, -318], rect_size: [200, 48] });

  b.patch("ScreenRoot/Window/DetailPanel/Header", { pos: [0, -40], rect_size: [750, 52] });
  b.patch("ScreenRoot/Window/DetailPanel/PolicyText", { pos: [0, 30], rect_size: [750, 80] });
  b.patch("ScreenRoot/Window/DetailPanel/DetailText", { pos: [0, -80], rect_size: [750, 220] });
  b.patch("ScreenRoot/Window/DetailPanel/BidMinusButton", { pos: [-290, -250], rect_size: [96, 80] });
  b.patch("ScreenRoot/Window/DetailPanel/BidPlusButton", { pos: [170, -250], rect_size: [96, 80] });
  b.patch("ScreenRoot/Window/DetailPanel/BidButton", { pos: [0, -340], rect_size: [340, 88] });
  b.patch("ScreenRoot/Window/DetailPanel/BidText", { pos: [-60, -250], rect_size: [280, 80] });

  // Bind new rows into TransferMarketUILogic
  const props = {};
  for (let i = 1; i <= 8; i++) {
    props[`ListingRow${i}`] = `ScreenRoot/Window/ListPanel/ListingRow${i}`;
  }
  b.write(ui("TransferMarketUI.ui"), {
    lint: true,
    strict: false,
      bind: { mlua: path.join(ROOT, "RootDesk/MyDesk/Market/UI/TransferMarketUILogic.mlua"), props },
  });
  console.log("  TransferMarket written");
}

function redesignGrowthItems() {
  console.log("\n== ExpeditionMaintenanceUI Growth Phase3 ==");
  const b = UIBuilder.read(ui("ExpeditionMaintenanceUI.ui"));
  b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  if (b.find("ScreenRoot/Dim")) b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
  b.patch("ScreenRoot/Window", { pos: [0, -20], rect_size: [1760, 920] });

  const growthPath = "ScreenRoot/Window/GrowthItemsTab";
  if (!b.find(growthPath)) {
    console.warn("  GrowthItemsTab missing");
    return;
  }
  b.patch(growthPath, { pos: [0, -15], rect_size: [1660, 730] });
  if (b.find(`${growthPath}/Title`)) b.patch(`${growthPath}/Title`, { pos: [0, -40], rect_size: [900, 52] });

  // Hide legacy action buttons (keep entities for binding stability, move off and disable later in mlua)
  const legacy = ["SkillStoneButton", "FragmentExchangeButton", "EngravingButton", "AwakeningButton", "InjuryRemedyButton"];
  for (const name of legacy) {
    const p = `${growthPath}/${name}`;
    if (b.find(p)) b.patch(p, { pos: [0, 2000], rect_size: [1, 1], enable: false });
  }
  if (b.find(`${growthPath}/GrowthItemsInventoryText`)) {
    b.patch(`${growthPath}/GrowthItemsInventoryText`, { pos: [0, 2000], rect_size: [1, 1], enable: false });
  }

  // Scroll grid: 24 stackables + 2 remedies + owned skill stones (up to 40 UI slots)
  if (!b.find(`${growthPath}/GrowthItemScroll`)) {
    b.scrollLayout(`${growthPath}/GrowthItemScroll`, {
      layout_type: 1,
      spacing: 8,
      cell_size: [240, 100],
      use_scroll: true,
      padding: [8, 8, 8, 8],
      pos: [0, 80],
      rect_size: [1580, 360],
      anchor: "middle-center",
    });
  } else {
    b.patch(`${growthPath}/GrowthItemScroll`, { pos: [0, 80], rect_size: [1580, 360] });
  }

  const props = {};
  for (let i = 1; i <= 40; i++) {
    const slot = `${growthPath}/GrowthItemScroll/GrowthItemSlot${i}`;
    if (!b.find(slot)) {
      b.button(slot, `슬롯 ${i}`, {
        pos: [0, 0],
        rect_size: [240, 96],
        font_size: 20,
        color: "#111827",
        bg_color: { r: 0.93, g: 0.9, b: 0.82, a: 1 },
      });
    } else {
      b.patch(slot, { rect_size: [240, 96] });
    }
    props[`GrowthItemSlot${i}`] = slot;
  }

  // Use panel
  if (!b.find(`${growthPath}/UsePanel`)) {
    b.panel(`${growthPath}/UsePanel`, {
      pos: [0, -250],
      rect_size: [1580, 260],
      color: { r: 0.18, g: 0.14, b: 0.1, a: 0.85 },
    });
  } else {
    b.patch(`${growthPath}/UsePanel`, { pos: [0, -250], rect_size: [1580, 260] });
  }
  b.text(`${growthPath}/UsePanel/UseDetailText`, "소모품을 선택하세요.", {
    pos: [-200, 40],
    rect_size: [1000, 140],
    size: 24,
    color: "#FFF4D6",
    alignment: 3,
  });
  b.button(`${growthPath}/UsePanel/UseActionButton`, "사용하기", {
    pos: [520, 0],
    rect_size: [300, 96],
    font_size: 28,
    color: "#111827",
    bg_color: { r: 0.95, g: 0.82, b: 0.25, a: 1 },
  });

  // Reuse GrowthItemsDetailText if exists → move into panel area visually via patch
  if (b.find(`${growthPath}/GrowthItemsDetailText`)) {
    b.patch(`${growthPath}/GrowthItemsDetailText`, { pos: [0, 2000], enable: false });
  }

  props.UseDetailText = `${growthPath}/UsePanel/UseDetailText`;
  props.UseActionButton = `${growthPath}/UsePanel/UseActionButton`;

  b.write(ui("ExpeditionMaintenanceUI.ui"), {
    lint: true,
    strict: false,
    bind: {
        mlua: path.join(ROOT, "RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua"),
      props,
    },
  });
  console.log("  GrowthItems written");
}

function finishPhase12Rest() {
  console.log("\n== Facility / CharacterDetail / HQ ==");
  // Facility
  {
    const b = UIBuilder.read(ui("FacilityManagementUI.ui"));
    b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
    if (b.find("ScreenRoot/Dim")) b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
    b.patch("ScreenRoot/Window", { pos: [0, -20], rect_size: [1760, 920] });
    const ents = b.listEntities();
    const sel = ents.find((e) => e.name === "SelectedText");
    const job = ents.find((e) => e.name === "JobText");
    if (sel) b.patch(rel(sel.path, "FacilityManagementUI"), { pos: [0, -105], rect_size: [700, 44] });
    if (job) b.patch(rel(job.path, "FacilityManagementUI"), { pos: [0, -160], rect_size: [700, 48] });
    // Job action grid
    const grid = [
      ["SelectCharacterButton", -190, -230],
      ["ScoutJobButton", 190, -230],
      ["HealJobButton", -190, -330],
      ["TrainJobButton", 190, -330],
      ["PromoteJobButton", -190, -430],
      ["ReleaseButton", 190, -430],
      ["RetireButton", -190, -530],
      ["RefreshButton", 190, -530],
      ["ClaimButton", -190, -630],
      ["CancelButton", 190, -630],
      ["AssignButton", -190, -730],
      ["UnassignButton", 190, -730],
    ];
    for (const [name, x, y] of grid) {
      const e = ents.find((x) => x.name === name);
      if (e) b.patch(rel(e.path, "FacilityManagementUI"), { pos: [x, y], rect_size: [340, 88] });
    }
    b.write(ui("FacilityManagementUI.ui"), { lint: true, strict: false });
  }
  // CharacterDetail
  {
    const b = UIBuilder.read(ui("CharacterDetailUI.ui"));
    b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
    if (b.find("ScreenRoot/Dim")) b.patch("ScreenRoot/Dim", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
    b.patch("ScreenRoot/Window", { pos: [0, -20], rect_size: [1760, 920] });
    const ents = b.listEntities();
    const map = {
      InstantScoutButton: [555, -420, 390, 76],
      InstructorCycleButton: [450, -340, 195, 68],
      InstructorConfirmButton: [660, -340, 195, 68],
    };
    for (const [name, [x, y, w, h]] of Object.entries(map)) {
      const e = ents.find((x) => x.name === name);
      if (e) b.patch(rel(e.path, "CharacterDetailUI"), { pos: [x, y], rect_size: [w, h] });
    }
    b.write(ui("CharacterDetailUI.ui"), { lint: true, strict: false });
  }
  // HQ
  {
    const b = UIBuilder.read(ui("HeadquartersUI.ui"));
    b.patch("ScreenRoot", { anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080] });
    b.patch("ScreenRoot/Window", { pos: [0, -20], rect_size: [1760, 920] });
    const ents = b.listEntities();
    const header = ents.find((e) => e.name === "HeaderText");
    const resource = ents.find((e) => e.name === "ResourceHudText");
    const state = ents.find((e) => e.name === "StateText");
    const content = ents.find((e) => e.name === "ContentRoot");
    if (header) b.patch(rel(header.path, "HeadquartersUI"), { pos: [0, -48], rect_size: [1200, 64] });
    if (resource) b.patch(rel(resource.path, "HeadquartersUI"), { pos: [-40, -48], rect_size: [700, 48], anchor: "top-right" });
    if (state) b.patch(rel(state.path, "HeadquartersUI"), { pos: [40, -48], rect_size: [400, 56], anchor: "top-left" });
    if (content) b.patch(rel(content.path, "HeadquartersUI"), { pos: [0, -15], rect_size: [1660, 730] });
    const dock = [
      ["ManagementButton", -675],
      ["ManualButton", -405],
      ["TransferMarketButton", -135],
      ["ShopButton", 135],
      ["MailboxButton", 405],
      ["ConvenienceButton", 675],
    ];
    for (const [name, x] of dock) {
      const e = ents.find((x) => x.name === name);
      // Convenience may live under HOME path
      const hit = ents.find((ent) => ent.name === name);
      if (hit) b.patch(rel(hit.path, "HeadquartersUI"), { pos: [x, -300], rect_size: [245, 100] });
    }
    const aux = [
      ["AllianceButton", -360],
      ["ChampionsButton", -180],
      ["HistoryButton", 0],
      ["OperationsButton", 180],
    ];
    for (const [name, x] of aux) {
      const hit = ents.find((ent) => ent.name === name);
      if (hit) b.patch(rel(hit.path, "HeadquartersUI"), { pos: [x, -165], rect_size: [160, 88] });
    }
    b.write(ui("HeadquartersUI.ui"), { lint: true, strict: false });
  }
  console.log("  rest written");
}

redesignTransferMarket();
redesignGrowthItems();
finishPhase12Rest();
console.log("\nPhase 3+4 (+rest) done.");
