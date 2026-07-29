const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  paper: "c24adedc9faa457daf4e4aae7cd663bb",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};
const UI_PATH = "ui/FacilityManagementUI.ui";
const b = UIBuilder.read(UI_PATH);
function text(p, v, o = {}) {
  b.text(p, v, o);
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: o.best_fit ?? false,
    MinSize: o.min_size ?? Math.min(o.size ?? 24, 24),
    MaxSize: o.max_size ?? o.size ?? 24,
    Overflow: o.overflow ?? 2,
  });
}
function button(p, v, o = {}) {
  b.button(p, v, {
    rect_size: [220, 88],
    font_size: 26,
    image_ruid: R.button,
    bg_color: "#FFFFFF",
    alpha: 1,
    color:
      o.color ??
      ((o.image_ruid ?? R.button) === R.ok ? "#653122" : "#FFF1C8"),
    ...o,
  });
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: o.min_size ?? 22,
    MaxSize: o.font_size ?? 26,
    Overflow: 2,
    Padding: { left: 14, right: 14, top: 8, bottom: 8 },
  });
}
function closeButton(p) {
  button(p, "", {
    anchor: "top-right",
    pos: [-58, -54],
    rect_size: [88, 88],
    image_ruid: R.close,
    alpha: 0,
  });
  b.sprite(`${p}/Icon`, {
    rect_size: [48, 48],
    image_ruid: R.close,
    color: "#FFFFFF",
    alpha: 1,
    raycast: false,
  });
  b.patch(p, { display_order: 1000 });
  b.patch(`${p}/Icon`, { display_order: 1001 });
}
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#17120D",
  alpha: 0.82,
  raycast: true,
});
b.sprite("ScreenRoot/Window", {
  pos: [0, -60],
  rect_size: [1600, 840],
  image_ruid: R.panel,
  color: "#FFFFFF",
  alpha: 1,
  raycast: true,
});
text("ScreenRoot/Window/Title", "원정대 성장 · 시설 관리", {
  anchor: "top-center",
  pos: [0, -48],
  rect_size: [980, 62],
  size: 42,
  bold: true,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 3,
});
closeButton("ScreenRoot/Window/CloseButton");
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
b.panel("ScreenRoot/Window/FacilityPanel", {
  pos: [-405, -10],
  rect_size: [690, 720],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/FacilityPanel", { display_order: 20 });
text("ScreenRoot/Window/FacilityPanel/Header", "시설과 보유 재화", {
  anchor: "top-center",
  pos: [0, -38],
  rect_size: [560, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
text("ScreenRoot/Window/FacilityPanel/FacilityText", "불러오는 중...", {
  anchor: "top-center",
  pos: [0, -96],
  rect_size: [590, 220],
  size: 26,
  color: "#4B3A28",
  alignment: 0,
  best_fit: true,
  min_size: 24,
});
button(
  "ScreenRoot/Window/FacilityPanel/ScoutUpgradeButton",
  "스카우트 본부 강화",
  {
    anchor: "bottom-center",
    pivot: [0.5, 0],
    pos: [0, 270],
    rect_size: [540, 88],
  },
);
button("ScreenRoot/Window/FacilityPanel/ClinicUpgradeButton", "치료소 강화", {
  anchor: "bottom-center",
  pivot: [0.5, 0],
  pos: [0, 180],
  rect_size: [540, 88],
});
button(
  "ScreenRoot/Window/FacilityPanel/AcademyUpgradeButton",
  "선호 방침 변경",
  {
    anchor: "bottom-center",
    pivot: [0.5, 0],
    pos: [0, 90],
    rect_size: [540, 88],
  },
);
button("ScreenRoot/Window/FacilityPanel/PromotionSpeedButton", "승급 6시간 단축", {
  anchor: "bottom-center",
  pivot: [0.5, 0],
  pos: [0, 0],
  rect_size: [540, 88],
});
b.panel("ScreenRoot/Window/JobPanel", {
  pos: [370, -10],
  rect_size: [800, 650],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/JobPanel", { display_order: 20 });
text("ScreenRoot/Window/JobPanel/Header", "작업 · 교관", {
  anchor: "top-center",
  pos: [0, -38],
  rect_size: [460, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
text("ScreenRoot/Window/JobPanel/SelectedText", "대상: 불러오는 중...", {
  anchor: "top-center",
  pos: [0, -86],
  rect_size: [560, 52],
  size: 25,
  bold: true,
  color: "#5E3417",
  best_fit: true,
  min_size: 23,
});
text("ScreenRoot/Window/JobPanel/JobText", "진행 중인 작업이 없습니다.", {
  anchor: "top-center",
  pos: [0, -140],
  rect_size: [660, 60],
  size: 24,
  color: "#4B3A28",
  best_fit: true,
  min_size: 22,
});
button("ScreenRoot/Window/JobPanel/SelectCharacterButton", "다음 캐릭터", {
  pos: [-190, 60],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/ScoutJobButton", "스카우트 시작", {
  pos: [190, 60],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/HealJobButton", "경상 치료", {
  pos: [-190, -25],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/TrainJobButton", "중상 치료", {
  pos: [190, -25],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/PromoteJobButton", "승급 준비", {
  pos: [-250, -110],
  rect_size: [230, 88],
});
button("ScreenRoot/Window/JobPanel/RetireButton", "은퇴하기", {
  pos: [0, -110],
  rect_size: [230, 88],
  font_size: 24,
});
button("ScreenRoot/Window/JobPanel/ReleaseButton", "방출하기", {
  pos: [250, -110],
  rect_size: [230, 88],
  font_size: 24,
});
button("ScreenRoot/Window/JobPanel/ClaimButton", "완료 수령", {
  pos: [-190, -195],
  rect_size: [330, 88],
  image_ruid: R.ok,
});
button("ScreenRoot/Window/JobPanel/CancelButton", "작업 취소", {
  pos: [190, -195],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/AssignButton", "교관 배정", {
  pos: [-190, -280],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/UnassignButton", "교관 해제", {
  pos: [190, -280],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/RefreshButton", "갱신", {
  anchor: "top-right",
  pivot: [1, 1],
  pos: [-18, -18],
  rect_size: [88, 88],
  font_size: 24,
  min_size: 20,
});
text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", {
  anchor: "bottom-center",
  pos: [0, 18],
  rect_size: [1240, 48],
  size: 25,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 2,
});
b.patch("ScreenRoot/Window/StatusText", { display_order: 910 });
b.panel("ScreenRoot/Window/ReleaseConfirm", {
  rect_size: [900, 500],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
  enable: false,
});
b.patch("ScreenRoot/Window/ReleaseConfirm", { display_order: 850 });
text("ScreenRoot/Window/ReleaseConfirm/Title", "캐릭터 방출 확인", {
  anchor: "top-center",
  pos: [0, -48],
  rect_size: [780, 62],
  size: 38,
  bold: true,
  color: "#55351B",
});
text(
  "ScreenRoot/Window/ReleaseConfirm/ReleaseQuoteText",
    "방출 견적을 불러오는 중...",
  {
    anchor: "top-center",
    pivot: [0.5, 1],
    pos: [0, -118],
    rect_size: [780, 230],
    size: 27,
    color: "#4B3A28",
    alignment: 0,
    best_fit: true,
    min_size: 24,
  },
);
button(
  "ScreenRoot/Window/ReleaseConfirm/ReleaseConfirmButton",
  "방출 확정",
  {
    anchor: "bottom-center",
    pivot: [0.5, 0],
    pos: [-180, 50],
    rect_size: [300, 88],
    image_ruid: R.ok,
  },
);
button(
  "ScreenRoot/Window/ReleaseConfirm/ReleaseCancelButton",
  "취소",
  {
    anchor: "bottom-center",
    pivot: [0.5, 0],
    pos: [180, 50],
    rect_size: [300, 88],
  },
);
b.write(UI_PATH, {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      CloseButton: "ScreenRoot/Window/CloseButton",
      RefreshButton: "ScreenRoot/Window/JobPanel/RefreshButton",
      ScoutUpgradeButton: "ScreenRoot/Window/FacilityPanel/ScoutUpgradeButton",
      ClinicUpgradeButton:
        "ScreenRoot/Window/FacilityPanel/ClinicUpgradeButton",
      AcademyUpgradeButton:
        "ScreenRoot/Window/FacilityPanel/AcademyUpgradeButton",
      PromotionSpeedButton:
        "ScreenRoot/Window/FacilityPanel/PromotionSpeedButton",
      SelectCharacterButton: "ScreenRoot/Window/JobPanel/SelectCharacterButton",
      ScoutJobButton: "ScreenRoot/Window/JobPanel/ScoutJobButton",
      HealJobButton: "ScreenRoot/Window/JobPanel/HealJobButton",
      TrainJobButton: "ScreenRoot/Window/JobPanel/TrainJobButton",
      PromoteJobButton: "ScreenRoot/Window/JobPanel/PromoteJobButton",
      RetireButton: "ScreenRoot/Window/JobPanel/RetireButton",
      ReleaseButton: "ScreenRoot/Window/JobPanel/ReleaseButton",
      ReleaseConfirm: "ScreenRoot/Window/ReleaseConfirm",
      ReleaseQuoteText:
        "ScreenRoot/Window/ReleaseConfirm/ReleaseQuoteText",
      ReleaseConfirmButton:
        "ScreenRoot/Window/ReleaseConfirm/ReleaseConfirmButton",
      ReleaseCancelButton:
        "ScreenRoot/Window/ReleaseConfirm/ReleaseCancelButton",
      ClaimButton: "ScreenRoot/Window/JobPanel/ClaimButton",
      CancelButton: "ScreenRoot/Window/JobPanel/CancelButton",
      AssignButton: "ScreenRoot/Window/JobPanel/AssignButton",
      UnassignButton: "ScreenRoot/Window/JobPanel/UnassignButton",
      FacilityText: "ScreenRoot/Window/FacilityPanel/FacilityText",
      SelectedText: "ScreenRoot/Window/JobPanel/SelectedText",
      JobText: "ScreenRoot/Window/JobPanel/JobText",
      StatusText: "ScreenRoot/Window/StatusText",
    },
  },
});
console.log(
  JSON.stringify({
    output: "ui/FacilityManagementUI.ui",
    entities: b.listEntities().length,
  }),
);
