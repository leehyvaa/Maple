const {
  UIBuilder,
} = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  inner: "360816ef52c648b788f50821e360e732",
  paper: "c24adedc9faa457daf4e4aae7cd663bb",
  menu: "f01d920b688a4937bb597e7b897d5740",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};

const C = {
  ink: "#4D2F19",
  muted: "#705437",
  cream: "#FFF1C8",
  success: "#DDF4D2",
  danger: "#8A2B24",
  white: "#FFFFFF",
};

const BODY = "3cf4cb29ae344577b9eed37e531688a4";
const LOOK = {
  guardian: { body: BODY, hair: "0cc2f40189c541e386db182b4cb81350", face: "081392f20552422eabfa0b1f932e329c", coat: "ccdf63054b0c4497a41cec2f9dcf6fe8", pants: "c7d62b453c3a429cbfb7214b6d93cf15", shoes: "8a67bb2ad02044f09b014e21b2949283", one: "a40025ecab024ecfbb61bdc3490ace7d" },
  scout: { body: BODY, hair: "56a38384231746d3b2c06e4cbba7756c", face: "8dc3e76d51d449b28a4953a2162aac74", coat: "7c32c34f75bd4272b1fe4645c1cf5292", pants: "60cd69af40d34427b25023b6b283fb57", shoes: "d17c62c7a81b43abaad097f53da9091d", two: "b38cb173f5554259aeafaeb9f7afd948" },
  mage: { body: BODY, hair: "90bddaded5c049d5a531ce388c3613ca", face: "b19ecdf523b74f3ba79887e2899dbe22", longcoat: "e571cf6d0fe34b14a3626e1dfcc340c1", shoes: "8d90bfb6fcb44494b7053bb313911f21", two: "6f25cf0054ad48bfa700fc5aa7648968" },
};

const b = new UIBuilder("M2ProductNavigationUI", 12, true);
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  DefaultShow: true,
  GroupOrder: 12,
  GroupType: 2,
});

function text(path, value, options = {}) {
  const size = options.size || 26;
  b.text(path, value, {
    size,
    color: C.ink,
    bestfit: true,
    min_size: Math.min(24, size),
    max_size: size,
    overflow: 1,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: options.bestfit !== false,
    MinSize: options.min_size || Math.min(24, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 28;
  const imageRuid = options.image_ruid || R.button;
  const textColor = options.color || (imageRuid === R.ok ? C.ink : C.cream);
  b.button(path, value, {
    rect_size: [260, 88],
    font_size: fontSize,
    image_ruid: imageRuid,
    bg_color: C.white,
    color: textColor,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: 24,
    MaxSize: fontSize,
    Overflow: 1,
  });
}

function panel(path, options = {}) {
  b.panel(path, {
    image_ruid: R.inner,
    color: C.white,
    alpha: 1,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
}

function addCostume(path, look) {
  b.addComponent(path, "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent",
    DefaultEquipUserId: "",
    UseCustomEquipOnly: true,
    CustomBodyEquip: look.body,
    CustomHairEquip: look.hair,
    CustomFaceEquip: look.face,
    CustomCoatEquip: look.coat || "",
    CustomPantsEquip: look.pants || "",
    CustomLongcoatEquip: look.longcoat || "",
    CustomShoesEquip: look.shoes,
    CustomOneHandedWeaponEquip: look.one || "",
    CustomTwoHandedWeaponEquip: look.two || "",
    Enable: true,
  });
}

function closeButton(path, options = {}) {
  b.button(path, "", {
    anchor: "top-right",
    pos: [-270, -48],
    rect_size: [88, 88],
    image_ruid: R.button,
    bg_color: { r: 1, g: 1, b: 1, a: 0 },
    color: C.cream,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 0 },
  });
  b.patchComponent(path, "MOD.Core.ButtonComponent", { Transition: 0 });
  b.patch(path, { display_order: 1000 });
  b.sprite(`${path}/Icon`, {
    rect_size: [48, 48],
    image_ruid: R.close,
    color: C.white,
    alpha: 1,
    raycast: false,
  });
  b.patch(`${path}/Icon`, { display_order: 1001 });
}

button("OpenButton", "탐험대 메뉴", {
  anchor: "bottom-right",
  pos: [-210, 235],
  rect_size: [280, 92],
  image_ruid: R.ok,
  enable: false,
});

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.patch("ScreenRoot", { display_order: 20 });
b.panel("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#000000",
  alpha: 0.18,
  raycast: true,
});
b.patch("ScreenRoot/Dim", { display_order: 0 });
panel("ScreenRoot/Window", {
  rect_size: [1840, 1000],
  image_ruid: R.panel,
  raycast: true,
});
b.patch("ScreenRoot/Window", { display_order: 10 });

text("ScreenRoot/Window/HeaderText", "원정대 운영실", {
  anchor: "top-left",
  pos: [270, -46],
  rect_size: [820, 68],
  size: 42,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
});
b.patch("ScreenRoot/Window/HeaderText", { display_order: 900 });
text("ScreenRoot/Window/StateText", "서버 연결됨", {
  anchor: "top-right",
  pos: [-370, -48],
  rect_size: [330, 56],
  size: 24,
  bold: true,
  color: C.success,
});
b.patch("ScreenRoot/Window/StateText", { display_order: 900 });

// The product home is the root destination, so it has no visible close affordance.
// The bound legacy close entity stays disabled; BackButton is enabled by the
// existing navigation logic only on child pages and supplies the shared 88/48 X.
closeButton("ScreenRoot/Window/CloseButton", {
  anchor: "middle-center",
  pos: [0, -300],
  enable: false,
});

panel("ScreenRoot/Window/ContentRoot", {
  pos: [0, -35],
  rect_size: [1720, 780],
  image_ruid: R.inner,
  raycast: true,
});
b.patch("ScreenRoot/Window/ContentRoot", { display_order: 20 });

const screens = [
  "HOME",
  "CHARACTER_LIST",
  "CHARACTER_DETAIL",
  "GROWTH_POLICY",
  "EQUIPMENT",
  "SQUAD",
  "DUNGEON_SELECT",
  "MANUAL_MAP",
  "ENCOUNTER",
  "REPLAY",
  "SETTLEMENT",
  "REPORT",
  "AUTO_DISPATCH",
  "AUTO_WAIT",
  "SCOUT",
  "CLINIC",
  "INSTRUCTOR",
  "ALLIANCE",
  "CHAMPIONS",
  "OPERATIONS",
];

const copy = {
  HOME: [
    "원정대 광장",
    "대원들의 준비 상태를 살펴보고, 아래 메뉴에서 바로 업무를 시작하세요.",
  ],
  ALLIANCE: [
    "연맹 본부",
    "연맹 창설 · 가입 · 기여 · 공동 목표를 관리합니다. 서버에서 확정된 정보만 표시됩니다.",
  ],
  CHAMPIONS: [
    "시즌 챔피언십",
    "시즌 등록 · 순위 · 보상을 확인합니다. 정식 시즌 전에는 준비 상태로 안내됩니다.",
  ],
  REPORT: [
    "최근 원정 기록",
    "서버 저장 기준 최근 20건의 정산 결과를 최신 순서로 표시합니다.",
  ],
  OPERATIONS: [
    "시설 운영 현황",
    "수동 탐험 · 자동 파견 · 정산 · 저장 상태를 한곳에서 확인합니다.",
  ],
};

for (const [index, id] of screens.entries()) {
  const path = `ScreenRoot/Window/ContentRoot/${id}`;
  b.empty(path, { anchor: "stretch", enable: index === 0 });
  const page = copy[id] || [
    `${String(index + 1).padStart(2, "0")} · ${id}`,
    "서버에서 화면 정보를 확인하고 있습니다. 잠시만 기다려 주세요.",
  ];
  const isHome = id === "HOME";
  text(`${path}/Title`, page[0], {
    anchor: "top-center",
    pos: [0, isHome ? -30 : -46],
    rect_size: [1440, 62],
    size: isHome ? 34 : 38,
    bold: true,
    color: isHome ? C.ink : C.cream,
  });
  const bodyOptions = id === "REPORT"
    ? {
        anchor: "top-center",
        pos: [0, -126],
        rect_size: [1420, 360],
        size: 26,
        color: C.cream,
        overflow: 2,
      }
    : {
        anchor: "top-center",
        pos: [0, isHome ? -88 : -116],
        rect_size: [1460, isHome ? 52 : 150],
        size: 26,
        color: isHome ? C.muted : C.cream,
        overflow: isHome ? 1 : 2,
      };
  text(`${path}/Body`, page[1], bodyOptions);
  if (isHome) {
    // HOME uses the headquarters header plus its own plaza/facility headings.
    // Keeping this generic title/description visible makes it bleed through the
    // large content panels and duplicates the same information.
    b.patch(`${path}/Title`, { enable: false });
    b.patch(`${path}/Body`, { enable: false });
  }
}

// HOME: a readable headquarters hub instead of a modal-looking button grid.
panel("ScreenRoot/Window/ContentRoot/HOME/PlazaPanel", {
  pos: [-270, 45],
  rect_size: [1060, 420],
  image_ruid: R.paper,
});
text("ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/Title", "대원 휴게 광장", {
  anchor: "top-left",
  pos: [34, -28],
  rect_size: [500, 48],
  size: 28,
  bold: true,
  color: C.ink,
  alignment: 3,
});
text(
  "ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/Hint",
  "출격 전 대원들이 장비를 점검하고 있습니다.",
  {
    anchor: "top-right",
    pos: [-30, -32],
    rect_size: [470, 42],
    size: 24,
    color: C.muted,
    alignment: 5,
  },
);

[
  ["Guardian", "수호자", -330, LOOK.guardian],
  ["Scout", "정찰자", 0, LOOK.scout],
  ["Mage", "마법사", 330, LOOK.mage],
].forEach(([key, role, x, look]) => {
  panel(`ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card`, {
    pos: [x, -45],
    rect_size: [290, 285],
    image_ruid: R.inner,
  });
  b.avatar(`ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card/Avatar`, {
    pos: [0, 26],
    rect_size: [180, 200],
    color: C.white,
    preserve_avatar: 1,
    raycast: false,
  });
  addCostume(`ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card/Avatar`, look);
  panel(`ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card/RoleBadge`, {
    anchor: "bottom-center",
    pos: [0, 20],
    rect_size: [210, 48],
    image_ruid: R.ok,
  });
  text(`ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card/Role`, role, {
    anchor: "bottom-center",
    pos: [0, 20],
    rect_size: [230, 46],
    size: 27,
    bold: true,
    color: C.ink,
  });
});

panel("ScreenRoot/Window/ContentRoot/HOME/FacilityPanel", {
  pos: [570, 45],
  rect_size: [500, 420],
  image_ruid: R.menu,
});
text("ScreenRoot/Window/ContentRoot/HOME/FacilityPanel/Title", "시설 바로가기", {
  anchor: "top-center",
  pos: [0, -30],
  rect_size: [420, 48],
  size: 30,
  bold: true,
  color: C.cream,
});
text(
  "ScreenRoot/Window/ContentRoot/HOME/FacilityPanel/Hint",
  "연맹 · 시즌 · 시설 · 기록",
  {
    anchor: "top-center",
    pos: [0, -84],
    rect_size: [420, 42],
    size: 24,
    color: C.cream,
  },
);

button("ScreenRoot/Window/ContentRoot/HOME/AllianceButton", "연맹", {
  pos: [455, 55],
  rect_size: [210, 96],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/ChampionsButton", "시즌", {
  pos: [685, 55],
  rect_size: [210, 96],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/OperationsButton", "시설 · 직업", {
  pos: [455, -70],
  rect_size: [210, 96],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/HistoryButton", "원정 기록", {
  pos: [685, -70],
  rect_size: [210, 96],
  font_size: 27,
  color: C.cream,
});

panel("ScreenRoot/Window/ContentRoot/HOME/HomeCosmeticBadge", {
  pos: [-270, 288], rect_size: [760, 56], image_ruid: R.menu,
});
text("ScreenRoot/Window/ContentRoot/HOME/HomeCosmeticText", "개인 거점 장식 · 기본", {
  pos: [-270, 288],
  rect_size: [700, 42],
  size: 24,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 2,
  enable: true,
});

panel("ScreenRoot/Window/ContentRoot/HOME/Dock", {
  pos: [0, -318],
  rect_size: [1640, 132],
  image_ruid: R.menu,
});
button("ScreenRoot/Window/ContentRoot/HOME/ManagementButton", "대원\n성장 · 장비", {
  pos: [-640, -318],
  rect_size: [300, 108],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/ManualButton", "탐험\n소대 · 던전 · 방식", {
  pos: [-320, -318],
  rect_size: [300, 108],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/TransferMarketButton", "이적시장\n캐릭터 경매", {
  pos: [0, -318],
  rect_size: [300, 108],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/MailboxButton", "우편함\n이적 결과 알림", {
  pos: [320, -318],
  rect_size: [300, 108],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/ConvenienceButton", "혜택 · 편의\n보급 · 패스 · 장식", {
  pos: [640, -318],
  rect_size: [300, 108],
  font_size: 25,
  image_ruid: R.ok,
});

button("ScreenRoot/Window/ContentRoot/REPORT/ReportPreviousButton", "이전 기록", {
  pos: [-180, -305],
  rect_size: [280, 88],
});
button("ScreenRoot/Window/ContentRoot/REPORT/ReportNextButton", "다음 기록", {
  pos: [180, -305],
  rect_size: [280, 88],
});

[
  ["PublishSnapshotButton", "소대 공개", -390, 55, R.ok],
  ["QuerySnapshotsButton", "공개 소대", -130, 55, R.button],
  ["AllianceRefreshButton", "연맹 조회", 130, 55, R.button],
  ["CreateAllianceButton", "연맹 창설", 390, 55, R.button],
  ["JoinAllianceButton", "가입", -390, -60, R.button],
  ["LeaveAllianceButton", "탈퇴", -130, -60, R.button],
  ["AttendAllianceButton", "출석", 130, -60, R.button],
  ["MissionAllianceButton", "미션 반영", 390, -60, R.button],
  ["DonateAllianceButton", "기부 +10", -390, -175, R.button],
  ["ShopAllianceButton", "공헌도 상점", -130, -175, R.button],
  ["WarDispatchButton", "대항전 파견", 130, -175, R.button],
  ["WarClaimButton", "개인 보상", 390, -175, R.button],
].forEach(([id, label, x, y, image]) => {
  button(`ScreenRoot/Window/ContentRoot/ALLIANCE/${id}`, label, {
    pos: [x, y],
    rect_size: [230, 88],
    font_size: 26,
    image_ruid: image,
  });
});

[
  ["RegisterSeasonButton", "이번 주 등록", -280, 30, R.ok],
  ["ChampionsRefreshButton", "시즌 조회", 0, 30, R.button],
  ["ResolveSeasonButton", "대진 결과", 280, 30, R.button],
  ["ResetSeasonButton", "시즌 초기화", -160, -100, R.button],
  ["SeasonCosmeticButton", "외형 보상", 160, -100, R.button],
].forEach(([id, label, x, y, image]) => {
  button(`ScreenRoot/Window/ContentRoot/CHAMPIONS/${id}`, label, {
    pos: [x, y],
    rect_size: [260, 88],
    image_ruid: image,
  });
});

button("ScreenRoot/Window/ContentRoot/OPERATIONS/QueryOperationsButton", "공유 저장 상태 확인", {
  pos: [0, -105],
  rect_size: [420, 92],
  image_ruid: R.ok,
});

closeButton("ScreenRoot/Window/BackButton", { enable: false });
button("ScreenRoot/Window/PrimaryButton", "선택", {
  anchor: "bottom-right",
  pos: [-120, 55],
  rect_size: [260, 88],
  image_ruid: R.ok,
  enable: false,
});

text("ScreenRoot/ToastText", "알림", {
  anchor: "top-center",
  pos: [0, -150],
  rect_size: [760, 82],
  size: 30,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
  enable: false,
});
b.patch("ScreenRoot/ToastText", { display_order: 2000 });

b.write("ui/M2ProductNavigationUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/M2NavigationUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      ContentRoot: "ScreenRoot/Window/ContentRoot",
      HeaderText: "ScreenRoot/Window/HeaderText",
      StateText: "ScreenRoot/Window/StateText",
      ToastText: "ScreenRoot/ToastText",
      OpenButton: "OpenButton",
      CloseButton: "ScreenRoot/Window/CloseButton",
      BackButton: "ScreenRoot/Window/BackButton",
      PrimaryButton: "ScreenRoot/Window/PrimaryButton",
      ManagementButton: "ScreenRoot/Window/ContentRoot/HOME/ManagementButton",
      ManualButton: "ScreenRoot/Window/ContentRoot/HOME/ManualButton",
      TransferMarketButton: "ScreenRoot/Window/ContentRoot/HOME/TransferMarketButton",
      MailboxButton: "ScreenRoot/Window/ContentRoot/HOME/MailboxButton",
      ConvenienceButton: "ScreenRoot/Window/ContentRoot/HOME/ConvenienceButton",
      AllianceButton: "ScreenRoot/Window/ContentRoot/HOME/AllianceButton",
      ChampionsButton: "ScreenRoot/Window/ContentRoot/HOME/ChampionsButton",
      HistoryButton: "ScreenRoot/Window/ContentRoot/HOME/HistoryButton",
      OperationsButton: "ScreenRoot/Window/ContentRoot/HOME/OperationsButton",
      ReportBody: "ScreenRoot/Window/ContentRoot/REPORT/Body",
      ReportPreviousButton: "ScreenRoot/Window/ContentRoot/REPORT/ReportPreviousButton",
      ReportNextButton: "ScreenRoot/Window/ContentRoot/REPORT/ReportNextButton",
      HomeCosmeticText: "ScreenRoot/Window/ContentRoot/HOME/HomeCosmeticText",
      AllianceBody: "ScreenRoot/Window/ContentRoot/ALLIANCE/Body",
      ChampionsBody: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Body",
      OperationsBody: "ScreenRoot/Window/ContentRoot/OPERATIONS/Body",
      PublishSnapshotButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/PublishSnapshotButton",
      QuerySnapshotsButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/QuerySnapshotsButton",
      CreateAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/CreateAllianceButton",
      AllianceRefreshButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/AllianceRefreshButton",
      JoinAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/JoinAllianceButton",
      LeaveAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/LeaveAllianceButton",
      AttendAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/AttendAllianceButton",
      MissionAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/MissionAllianceButton",
      ShopAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/ShopAllianceButton",
      WarDispatchButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/WarDispatchButton",
      WarClaimButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/WarClaimButton",
      DonateAllianceButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/DonateAllianceButton",
      RegisterSeasonButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/RegisterSeasonButton",
      ChampionsRefreshButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/ChampionsRefreshButton",
      ResolveSeasonButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/ResolveSeasonButton",
      ResetSeasonButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/ResetSeasonButton",
      SeasonCosmeticButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/SeasonCosmeticButton",
      QueryOperationsButton: "ScreenRoot/Window/ContentRoot/OPERATIONS/QueryOperationsButton",
    },
  },
});

console.log(
  JSON.stringify({
    output: "ui/M2ProductNavigationUI.ui",
    screens: screens.length,
    entities: b.listEntities().length,
  }),
);
