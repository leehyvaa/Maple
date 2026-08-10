const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");
const UI_PATH = "ui/MailboxUI.ui";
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
    rect_size: [300, 88],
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
  alpha: 0.84,
  raycast: true,
});
b.sprite("ScreenRoot/Window", {
  pos: [0, -60],
  rect_size: [1600, 840],
  image_ruid: R.panel,
  color: "#FFFFFF",
  raycast: true,
});
text("ScreenRoot/Window/Title", "우편함", {
	anchor: "top-center",
	pos: [-450, -54],
  rect_size: [560, 66],
  size: 44,
  bold: true,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
closeButton("ScreenRoot/Window/CloseButton");
b.panel("ScreenRoot/Window/ListPanel", {
  pos: [-390, -10],
  rect_size: [720, 650],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/ListPanel", { display_order: 20 });
text("ScreenRoot/Window/ListPanel/Header", "받은 우편", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [640, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
button("ScreenRoot/Window/ListPanel/ItemTemplate", "우편", {
  anchor: "center", pos: [0, 0], rect_size: [610, 88],
  font_size: 25, min_size: 22,
});
button("ScreenRoot/Window/GeneralTab", "일반 우편", {
  anchor: "top-left", pos: [260, -132], rect_size: [260, 88],
});
button("ScreenRoot/Window/MarketTab", "거래 우편", {
  anchor: "top-left", pos: [540, -132], rect_size: [260, 88],
});
b.upsertComponent("/ui/MailboxUI/ScreenRoot/Window/ListPanel", "script.RecycleScrollView", {
  ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1,
});
b.panel("ScreenRoot/Window/DetailPanel", {
  pos: [375, -10],
  rect_size: [750, 650],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/DetailPanel", { display_order: 20 });
text("ScreenRoot/Window/DetailPanel/Header", "우편 내용", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [670, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
text("ScreenRoot/Window/DetailPanel/DetailText", "우편을 선택하세요.", {
  anchor: "top-center",
  pos: [0, -105],
  rect_size: [650, 390],
  size: 27,
  color: "#4B3A28",
  alignment: 0,
  best_fit: true,
  min_size: 24,
});
button("ScreenRoot/Window/DetailPanel/ReadButton", "읽음 처리", {
  anchor: "bottom-center",
  pos: [0, 45],
  rect_size: [320, 88],
  image_ruid: R.ok,
});
button("ScreenRoot/Window/DetailPanel/ClaimButton", "첨부 받기", {
  anchor: "bottom-center", pos: [180, 45], rect_size: [280, 88], image_ruid: R.ok,
});
b.patch("ScreenRoot/Window/DetailPanel/ReadButton", { pos: [-180, 45], rect_size: [280, 88] });
button("ScreenRoot/Window/RefreshButton", "우편 갱신", {
  anchor: "top-right",
  pivot: [1, 1],
  pos: [-245, -28],
  rect_size: [220, 88],
});
b.patch("ScreenRoot/Window/RefreshButton", { display_order: 920 });
text("ScreenRoot/Window/StatusText", "우편함 확인 중", {
  anchor: "bottom-center",
  pos: [0, 18],
  rect_size: [1040, 48],
  size: 25,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 2,
});
b.patch("ScreenRoot/Window/StatusText", { display_order: 910 });
const props = {
  ScreenRoot: "ScreenRoot",
  CloseButton: "ScreenRoot/Window/CloseButton",
  GeneralTab: "ScreenRoot/Window/GeneralTab",
  MarketTab: "ScreenRoot/Window/MarketTab",
  RefreshButton: "ScreenRoot/Window/RefreshButton",
  MailRecyclerEntity: "ScreenRoot/Window/ListPanel",
  ReadButton: "ScreenRoot/Window/DetailPanel/ReadButton",
  ClaimButton: "ScreenRoot/Window/DetailPanel/ClaimButton",
  DetailText: "ScreenRoot/Window/DetailPanel/DetailText",
  StatusText: "ScreenRoot/Window/StatusText",
};
b.write(UI_PATH, {
  lint: true,
  strict: true,
  lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua", props },
});
console.log(
  JSON.stringify({
    output: "ui/MailboxUI.ui",
    entities: b.listEntities().length,
  }),
);
