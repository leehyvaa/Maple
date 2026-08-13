const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C, applyCloseChrome, CLOSE_CHROME } = require("./lib/dungeon_explorers_theme.cjs");

const BODY = "3cf4cb29ae344577b9eed37e531688a4";
const LOOK = {
  guardian: { body: BODY, hair: "0cc2f40189c541e386db182b4cb81350", face: "081392f20552422eabfa0b1f932e329c", coat: "ccdf63054b0c4497a41cec2f9dcf6fe8", pants: "c7d62b453c3a429cbfb7214b6d93cf15", shoes: "8a67bb2ad02044f09b014e21b2949283", one: "a40025ecab024ecfbb61bdc3490ace7d" },
  scout: { body: BODY, hair: "56a38384231746d3b2c06e4cbba7756c", face: "8dc3e76d51d449b28a4953a2162aac74", coat: "7c32c34f75bd4272b1fe4645c1cf5292", pants: "60cd69af40d34427b25023b6b283fb57", shoes: "d17c62c7a81b43abaad097f53da9091d", two: "b38cb173f5554259aeafaeb9f7afd948" },
  mage: { body: BODY, hair: "90bddaded5c049d5a531ce388c3613ca", face: "b19ecdf523b74f3ba79887e2899dbe22", longcoat: "e571cf6d0fe34b14a3626e1dfcc340c1", shoes: "8d90bfb6fcb44494b7053bb313911f21", two: "6f25cf0054ad48bfa700fc5aa7648968" },
};

const b = UIBuilder.read("ui/HeadquartersUI.ui");
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  // The global controller toggles ScreenRoot, so the group itself must stay
  // active. DefaultType avoids treating the headquarters shell as an
  // auto-open popup while preserving the exclusive-screen coordinator flow.
  DefaultShow: true,
  GroupOrder: 12,
  GroupType: 1,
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
  applyCloseChrome(b, path, options);
}

for (const leftover of [
  "OpenButton",
  "ScreenRoot/Window/PrimaryButton",
  "ScreenRoot/Window/ContentRoot/HOME/LiveOpsButton",
  "ScreenRoot/Window/ContentRoot/HOME/ObjectivesButton",
  "ScreenRoot/Window/ContentRoot/HOME/GuideButton",
  "ScreenRoot/Window/ContentRoot/HOME/AdminButton",
]) {
  if (b.find(leftover)) b.remove(leftover);
}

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
  pos: [0, -140],
  rect_size: [1720, 800],
  image_ruid: R.panel,
  raycast: true,
});
b.patch("ScreenRoot/Window", { display_order: 10 });

[
  ["LiveOpsButton", "ui.p2.home.events"],
  ["ObjectivesButton", "ui.p2.home.objectives"],
  ["GuideButton", "ui.p2.home.guide"],
  ["AdminButton", "ui.p2.home.admin"],
].forEach(([name, key], index) => {
  const path = `ScreenRoot/Window/${name}`;
  button(path, key, {
    anchor: "top-left",
    pivot: [0, 1],
    pos: [16 + index * 96, -16],
    rect_size: [88, 88],
    font_size: 22,
    color: C.cream,
    enable: true,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { IsLocalizationKey: true });
  b.patch(path, { display_order: 920 });
});

text("ScreenRoot/Window/HeaderText", "원정대 운영실", {
  anchor: "top-left",
  pivot: [0, 1],
  pos: [420, -46],
  rect_size: [520, 68],
  size: 42,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
});
b.patch("ScreenRoot/Window/HeaderText", { display_order: 900 });
text("ScreenRoot/Window/StateText", "운영 준비 완료", {
  anchor: "top-right",
  pos: [-468, -48],
  rect_size: [400, 56],
  size: 24,
  bold: true,
  color: C.success,
});
b.patch("ScreenRoot/Window/StateText", { display_order: 900 });

closeButton("ScreenRoot/Window/CloseButton", {
  enable: false,
});
if (b.find("ScreenRoot/Window/BackButton")) b.remove("ScreenRoot/Window/BackButton");

// HOME uses the same top-right slot as 돌아가기. Child screens shift this
// plate left at runtime so both chrome buttons can show together.
button("ScreenRoot/Window/SettingsButton", "설정", {
  anchor: "top-right",
  pivot: [0.5, 0.5],
  pos: CLOSE_CHROME.pos,
  rect_size: CLOSE_CHROME.size,
  font_size: CLOSE_CHROME.font_size,
  display_order: 950,
});

panel("ScreenRoot/Window/ContentRoot", {
  pos: [0, -35],
  rect_size: [1600, 680],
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
  "ALLIANCE_SOCIAL",
  "CHAMPIONS",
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
  ALLIANCE_SOCIAL: [
    "연맹 소셜 홀",
    "연맹 채팅과 공지를 확인하고, 전투 능력에 영향을 주지 않는 연맹 상징을 꾸밉니다.",
  ],
  CHAMPIONS: [
    "시즌 챔피언십",
    "A 또는 B 중 하나만 9명 명단을 제출합니다. 예선 3판, 본선 1판이며 라운드마다 3명을 고릅니다.",
  ],
  REPORT: [
    "최근 원정 기록",
    "서버 저장 기준 최근 20건의 정산 결과를 최신 순서로 표시합니다.",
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
  if (isHome) continue;
  text(`${path}/Title`, page[0], {
    anchor: "top-center",
    pos: [0, -46],
    rect_size: [1440, 62],
    size: 38,
    bold: true,
    color: C.cream,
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
        pos: [0, -116],
        rect_size: [1460, 150],
        size: 26,
        color: C.cream,
        overflow: 2,
      };
  text(`${path}/Body`, page[1], bodyOptions);
}

b.patch("ScreenRoot/Window/ContentRoot/ALLIANCE/Body", { pos: [0, -116], rect_size: [1460, 76] });
b.patch("ScreenRoot/Window/ContentRoot/CHAMPIONS/Body", { pos: [0, -90], rect_size: [1460, 64], size: 22 });

// HOME: a readable headquarters hub instead of a modal-looking button grid.
panel("ScreenRoot/Window/ContentRoot/HOME/PlazaPanel", {
  pos: [-270, 8],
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
	pos: [560, 45],
	rect_size: [480, 500],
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
  "연맹 · 챔피언십 · 시설 · 기록",
  {
    anchor: "top-center",
    pos: [0, -84],
    rect_size: [420, 42],
    size: 24,
    color: C.cream,
  },
);

// Historical HOME control placement (310c231 / d3bd1f8 topology).
// Hub 2x2 raised; mailbox under hub; scout occupies former mailbox dock slot.
button("ScreenRoot/Window/ContentRoot/HOME/AllianceButton", "연맹", {
  pos: [450, 99],
  rect_size: [200, 88],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/ChampionsButton", "챔피언십", {
  pos: [670, 99],
  rect_size: [200, 88],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/HistoryButton", "원정 기록", {
  pos: [450, -5],
  rect_size: [200, 88],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/OperationsButton", "시설 관리", {
  pos: [670, -5],
  rect_size: [200, 88],
  font_size: 27,
  color: C.cream,
});
button("ScreenRoot/Window/ContentRoot/HOME/MailboxButton", "우편함", {
  pos: [560, -107],
  rect_size: [420, 88],
  font_size: 27,
  color: C.cream,
});

panel("ScreenRoot/Window/ContentRoot/HOME/HomeCosmeticBadge", {
  pos: [-270, 288],
  rect_size: [760, 56],
  image_ruid: R.menu,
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
  pos: [0, -300],
  rect_size: [1600, 120],
  image_ruid: R.menu,
});
button("ScreenRoot/Window/ContentRoot/HOME/ManagementButton", "정비하기", {
  pos: [-675, -300],
  rect_size: [245, 100],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/ManualButton", "탐험하기", {
  pos: [-405, -300],
  rect_size: [245, 100],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/TransferMarketButton", "이적시장", {
  pos: [-135, -300],
  rect_size: [245, 100],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/ShopButton", "상점", {
  pos: [135, -300],
  rect_size: [245, 100],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/ScoutButton", "스카우트", {
  pos: [405, -300],
  rect_size: [245, 100],
  font_size: 27,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/HOME/ConvenienceButton", "시즌패스", {
  pos: [675, -300],
  rect_size: [245, 100],
  font_size: 25,
  image_ruid: R.ok,
});

button("ScreenRoot/Window/ContentRoot/REPORT/ReportPreviousButton", "이전 기록", {
  pos: [-180, -292],
  rect_size: [280, 88],
});
button("ScreenRoot/Window/ContentRoot/REPORT/ReportNextButton", "다음 기록", {
  pos: [180, -292],
  rect_size: [280, 88],
});

[
  ["AllianceRefreshButton", "현황 갱신", -390, 24, R.button],
  ["CreateAllianceButton", "연맹 창설", -130, 24, R.button],
  ["JoinAllianceButton", "연맹 가입", 130, 24, R.button],
  ["LeaveAllianceButton", "연맹 탈퇴", 390, 24, R.button],
  ["AttendAllianceButton", "연맹 출석", -390, -80, R.button],
  ["MissionAllianceButton", "미션 완료", -130, -80, R.button],
  ["DonateAllianceButton", "공헌도 기부", 130, -80, R.button],
  ["ShopAllianceButton", "공헌도 상점", 390, -80, R.button],
  ["WarDispatchButton", "대항전 파견", -130, -184, R.button],
  ["WarClaimButton", "대항전 보상", 130, -184, R.button],
].forEach(([id, label, x, y, image]) => {
  button(`ScreenRoot/Window/ContentRoot/ALLIANCE/${id}`, label, {
    pos: [x, y],
    rect_size: [230, 88],
    font_size: 26,
    image_ruid: image,
  });
});

button("ScreenRoot/Window/ContentRoot/ALLIANCE/SocialOpenButton", "연맹 소셜 홀", {
  pos: [0, -288],
  rect_size: [460, 88],
  font_size: 28,
  image_ruid: R.ok,
});

// ALLIANCE_SOCIAL: bounded member chat/notice plus noncombat identity choices.
panel("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel", {
  pos: [-405, -72],
  rect_size: [760, 500],
  image_ruid: R.paper,
});
text("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/Title", "연맹 채팅", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [680, 52],
  size: 30,
  bold: true,
});
text("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/ChatFeedText", "최근 대화를 불러오는 중입니다.", {
  anchor: "top-center",
  pos: [0, -92],
  rect_size: [680, 190],
  size: 24,
  bestfit: false,
  min_size: 22,
  overflow: 2,
});
b.textInput("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/ChatInput", {
  anchor: "bottom-left",
  pos: [30, 112],
  rect_size: [440, 88],
  text: "",
  placeholder: "메시지 120자 · 공지 200자",
  char_limit: 200,
  font_size: 24,
  color: C.ink,
  bg_color: C.white,
  alpha: 1,
  line_type: 1,
});
b.patchComponent("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/ChatInput", "MOD.Core.TextGUIRendererComponent", {
  Font: "Maple",
  BestFit: true,
  MinSize: 22,
  MaxSize: 24,
  Overflow: 2,
  Padding: { left: 16, right: 16, top: 8, bottom: 8 },
});
button("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/SendChatButton", "보내기", {
  anchor: "bottom-right",
  pos: [-30, 112],
  rect_size: [180, 88],
  font_size: 24,
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/RefreshSocialButton", "새로고침", {
  anchor: "bottom-left",
  pos: [30, 18],
  rect_size: [250, 88],
  font_size: 24,
});
button("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/SetNoticeButton", "공지로 등록", {
  anchor: "bottom-right",
  pos: [-30, 18],
  rect_size: [250, 88],
  font_size: 24,
});

panel("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel", {
  pos: [405, -72],
  rect_size: [760, 500],
  image_ruid: R.paper,
});
text("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/NoticeText", "공지 없음", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [680, 86],
  size: 24,
  bold: true,
  overflow: 2,
});
text("ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/IdentityText", "연맹 상징을 불러오는 중입니다.", {
  anchor: "top-center",
  pos: [0, -122],
  rect_size: [680, 110],
  size: 24,
  bestfit: false,
  min_size: 22,
  overflow: 2,
});
[
  ["IdentityEmblemButton", "문장 · 참나무", -185, -98, R.ok],
  ["IdentityHallButton", "홀 · 서고", 185, -98, R.button],
  ["IdentityTrophyButton", "전리품 · 보스 사냥꾼", -185, -205, R.button],
  ["IdentityMonumentButton", "기념물 · 연대", 185, -205, R.button],
].forEach(([id, label, x, y, image]) => {
  button(`ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/${id}`, label, {
    pos: [x, y],
    rect_size: [330, 88],
    font_size: 24,
    image_ruid: image,
  });
});

[
  ["MajorLeagueButton", "✓ 챔피언십 A", -280, 78, R.ok],
  ["MinorLeagueButton", "챔피언십 B", 0, 78, R.button],
  ["RegisterSeasonButton", "9명 명단 제출", 280, 78, R.ok],
  ["ChampionsRefreshButton", "대회 현황", -160, 0, R.button],
  ["SeasonCosmeticButton", "시즌 외형", 160, 0, R.button],
].forEach(([id, label, x, y, image]) => {
  button(`ScreenRoot/Window/ContentRoot/CHAMPIONS/${id}`, label, {
    pos: [x, y],
    rect_size: [260, 72],
    image_ruid: image,
  });
});
for (let index = 1; index <= 9; index += 1) {
  const col = (index - 1) % 3;
  const row = Math.floor((index - 1) / 3);
  button(`ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster${index}Button`, `명단 ${index}`, {
    pos: [-280 + col * 280, -86 - row * 64],
    rect_size: [250, 56],
    font_size: 22,
  });
}
[
  ["JoinChampionsQueueButton", "매칭 시작", -420, -290, R.ok],
  ["StrategyBossButton", "보스 우선", -140, -290, R.button],
  ["StrategyFastButton", "몬스터", 140, -290, R.button],
  ["StrategyTreasureButton", "자원", 420, -290, R.button],
  ["StrategySafeButton", "밸런스", -140, -352, R.button],
  ["SubmitChampionsRoundButton", "라운드 제출", 140, -352, R.ok],
].forEach(([id, label, x, y, image]) => {
  button(`ScreenRoot/Window/ContentRoot/CHAMPIONS/${id}`, label, {
    pos: [x, y],
    rect_size: [240, 56],
    font_size: 22,
    image_ruid: image,
  });
});

for (const leftover of [
  "OpenButton",
  "ScreenRoot/Window/PrimaryButton",
  "ScreenRoot/Window/ContentRoot/HOME/LiveOpsButton",
  "ScreenRoot/Window/ContentRoot/HOME/ObjectivesButton",
  "ScreenRoot/Window/ContentRoot/HOME/GuideButton",
  "ScreenRoot/Window/ContentRoot/HOME/AdminButton",
]) {
  if (b.find(leftover)) b.remove(leftover);
}

b.write("ui/HeadquartersUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      ContentRoot: "ScreenRoot/Window/ContentRoot",
      HeaderText: "ScreenRoot/Window/HeaderText",
      StateText: "ScreenRoot/Window/StateText",
      CloseButton: "ScreenRoot/Window/CloseButton",
      SettingsButton: "ScreenRoot/Window/SettingsButton",
      ManagementButton: "ScreenRoot/Window/ContentRoot/HOME/ManagementButton",
      ManualButton: "ScreenRoot/Window/ContentRoot/HOME/ManualButton",
      TransferMarketButton: "ScreenRoot/Window/ContentRoot/HOME/TransferMarketButton",
      ShopButton: "ScreenRoot/Window/ContentRoot/HOME/ShopButton",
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
      ChatFeedText: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/ChatFeedText",
      ChatInput: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/ChatInput",
      NoticeText: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/NoticeText",
      IdentityText: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/IdentityText",
      ChampionsBody: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Body",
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
      SocialOpenButton: "ScreenRoot/Window/ContentRoot/ALLIANCE/SocialOpenButton",
      SendChatButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/SendChatButton",
      RefreshSocialButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/RefreshSocialButton",
      SetNoticeButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/ChatPanel/SetNoticeButton",
      IdentityEmblemButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/IdentityEmblemButton",
      IdentityHallButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/IdentityHallButton",
      IdentityTrophyButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/IdentityTrophyButton",
      IdentityMonumentButton: "ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL/IdentityPanel/IdentityMonumentButton",
      RegisterSeasonButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/RegisterSeasonButton",
      ChampionsRefreshButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/ChampionsRefreshButton",
      MajorLeagueButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/MajorLeagueButton",
      MinorLeagueButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/MinorLeagueButton",
      SeasonCosmeticButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/SeasonCosmeticButton",
      ChampionsRoster1Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster1Button",
      ChampionsRoster2Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster2Button",
      ChampionsRoster3Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster3Button",
      ChampionsRoster4Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster4Button",
      ChampionsRoster5Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster5Button",
      ChampionsRoster6Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster6Button",
      ChampionsRoster7Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster7Button",
      ChampionsRoster8Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster8Button",
      ChampionsRoster9Button: "ScreenRoot/Window/ContentRoot/CHAMPIONS/Roster9Button",
      JoinChampionsQueueButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/JoinChampionsQueueButton",
      StrategyBossButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/StrategyBossButton",
      StrategyFastButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/StrategyFastButton",
      StrategyTreasureButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/StrategyTreasureButton",
      StrategySafeButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/StrategySafeButton",
      SubmitChampionsRoundButton: "ScreenRoot/Window/ContentRoot/CHAMPIONS/SubmitChampionsRoundButton",
    },
  },
});

console.log(
  JSON.stringify({
    output: "ui/HeadquartersUI.ui",
    screens: screens.length,
    entities: b.listEntities().length,
  }),
);
