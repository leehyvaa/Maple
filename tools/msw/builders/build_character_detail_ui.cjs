const fs = require("fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R } = require("./lib/dungeon_explorers_theme.cjs");
const UI_PATH = "ui/CharacterDetailUI.ui";
const b = fs.existsSync(UI_PATH) ? UIBuilder.read(UI_PATH) : new UIBuilder("CharacterDetailUI", 5, true);

function text(path, value, options = {}) {
  const fontSize = Math.max(options.size ?? 24, 24);
  b.text(path, value, { ...options, size: fontSize });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: options.bold ? 1 : 0,
    BestFit: options.best_fit ?? true,
    MinSize: Math.max(options.min_size ?? Math.min(fontSize, 24), 24),
    MaxSize: Math.max(options.max_size ?? fontSize, 24),
    Overflow: options.overflow ?? 2,
    Padding: { left: 10, right: 10, top: 6, bottom: 6 },
  });
}

function button(path, value, options = {}) {
  const image = options.image_ruid ?? R.button;
  const fontSize = Math.max(options.font_size ?? 25, 24);
  b.button(path, value, {
    rect_size: [250, 88], font_size: 25, image_ruid: image, bg_color: "#FFFFFF", alpha: 1,
    color: options.color ?? (image === R.ok ? "#653122" : "#FFF1C8"), ...options, font_size: fontSize,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true,
    MinSize: Math.max(options.min_size ?? 24, 24), MaxSize: fontSize, Overflow: 2,
    Padding: { left: 14, right: 14, top: 8, bottom: 8 },
  });
}

function closeButton(path) {
  button(path, "", {
    anchor: "top-right", pos: [-64, -52], rect_size: [88, 88], image_ruid: R.close,
    alpha: 0, font_size: 24,
  });
  b.patch(path, { display_order: 1000 });
  b.sprite(`${path}/Icon`, {
    pos: [0, 0], rect_size: [48, 48], image_ruid: R.close,
    color: "#FFFFFF", alpha: 1, raycast: false,
  });
  b.patch(`${path}/Icon`, { display_order: 1001 });
}

function arrowButton(path, label, options = {}) {
  button(path, label, {
    rect_size: [88, 88], font_size: 28, image_ruid: R.secondary, color: "#FFF1C8",
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Text: label, Font: "Maple", FontStyle: 1, FontSize: 28, BestFit: true,
    MinSize: 22, MaxSize: 28, HorizontalAlignment: 2, VerticalAlignment: 512,
    FontColor: { r: 1, g: 0.945, b: 0.784, a: 1 }, OutlineWidth: 1,
    OutlineColor: { r: 0.29, g: 0.18, b: 0.09, a: 1 }, Enable: true,
  });
}

function appearanceRow(path, label, x, y, displayOrder) {
  b.sprite(path, {
    anchor: "top-center", pos: [x, y], rect_size: [208, 88], image_ruid: R.notification,
    color: "#162335", alpha: 0.94, raycast: false,
  });
  b.patch(path, { display_order: displayOrder });
  arrowButton(`${path}/Prev`, "<", { anchor: "middle-left", pos: [0, 0], rect_size: [88, 88] });
  b.text(`${path}/Value`, label, {
    anchor: "middle-center", pos: [0, 0], rect_size: [112, 88], size: 20,
    color: "#FFF1C8", bold: true, alignment: 4, raycast: false,
  });
  b.patch(`${path}/Value`, { display_order: 5 });
  b.patchComponent(`${path}/Value`, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 18, MaxSize: 20, Overflow: 2,
    Padding: { left: 4, right: 4, top: 4, bottom: 4 },
  });
  arrowButton(`${path}/Next`, ">", { anchor: "middle-right", pos: [0, 0], rect_size: [88, 88] });
}

for (const leftover of [
  "OpenButton",
  "ScreenRoot/Window/Right/InstantScoutButton",
  "ScreenRoot/Window/Right/HairButton",
  "ScreenRoot/Window/Right/FaceButton",
  "ScreenRoot/Window/Right/OutfitButton",
  "ScreenRoot/Window/Right/WingButton",
  "ScreenRoot/Window/Right/HairRow",
  "ScreenRoot/Window/Right/FaceRow",
  "ScreenRoot/Window/Right/OutfitRow",
  "ScreenRoot/Window/Right/WingRow",
]) {
  if (b.find(leftover)) b.remove(leftover);
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.addComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent",
  GroupAlpha: 1,
  Interactable: true,
  BlocksRaycasts: true,
  Enable: true,
});
b.panel("ScreenRoot/Dim", { anchor: "stretch", color: "#080604", alpha: 0.9, raycast: true });
b.sprite("ScreenRoot/Window", { pos: [0, -90], rect_size: [1660, 900], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true });
text("ScreenRoot/Window/Title", "대원 기록 · 관계 · 외형", {
  anchor: "top-center", pos: [-80, -42], rect_size: [980, 64], size: 42, bold: true,
  color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3, min_size: 34,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
closeButton("ScreenRoot/Window/CloseButton");

b.panel("ScreenRoot/Window/Left", { pos: [-550, -15], rect_size: [480, 780], color: "#FFF1CF", alpha: 1, raycast: true });
b.panel("ScreenRoot/Window/Center", { pos: [0, -15], rect_size: [570, 780], color: "#F7E6BF", alpha: 1, raycast: true });
b.panel("ScreenRoot/Window/Right", { pos: [555, -15], rect_size: [500, 780], color: "#FFF1CF", alpha: 1, raycast: true });

b.avatar("ScreenRoot/Window/Left/AvatarPreview", {
  anchor: "top-center", pos: [0, -95], pivot: [0.5, 1], rect_size: [330, 305], preserve_avatar: 1, raycast: false,
});
b.addComponent("ScreenRoot/Window/Left/AvatarPreview", "MOD.Core.CostumeManagerComponent", {
  "@type": "MOD.Core.CostumeManagerComponent", DefaultEquipUserId: "", UseCustomEquipOnly: true,
  CustomBodyEquip: "3cf4cb29ae344577b9eed37e531688a4",
  CustomHairEquip: "0cc2f40189c541e386db182b4cb81350",
  CustomFaceEquip: "081392f20552422eabfa0b1f932e329c",
  CustomCoatEquip: "ccdf63054b0c4497a41cec2f9dcf6fe8",
  CustomPantsEquip: "c7d62b453c3a429cbfb7214b6d93cf15",
  CustomLongcoatEquip: "", CustomShoesEquip: "8a67bb2ad02044f09b014e21b2949283",
  CustomOneHandedWeaponEquip: "a40025ecab024ecfbb61bdc3490ace7d", CustomTwoHandedWeaponEquip: "", Enable: true,
});
text("ScreenRoot/Window/Left/NameText", "대원", { anchor: "top-center", pos: [0, -46], rect_size: [400, 54], size: 31, bold: true, color: "#5B351B" });
text("ScreenRoot/Window/Left/CharacterInfoText", "Lv.1 · 승급 0", { anchor: "top-center", pos: [0, -406], rect_size: [420, 34], size: 25, color: "#5B351B" });
button("ScreenRoot/Window/Left/PersonalityBadge", "성격: 대담함", {
  anchor: "top-center", pos: [0, -446], rect_size: [340, 88], font_size: 23, image_ruid: R.button, color: "#FFF1C8",
});
b.addComponent("ScreenRoot/Window/Left/PersonalityBadge", "MOD.Core.UITouchReceiveComponent", {
  "@type": "MOD.Core.UITouchReceiveComponent", Enable: true,
});
text("ScreenRoot/Window/Left/RosterText", "보유 0 / 15", { anchor: "top-center", pos: [0, -540], pivot: [0.5, 1], rect_size: [420, 36], size: 23, color: "#6B4B2A" });
button("ScreenRoot/Window/Left/PrevButton", "이전", { anchor: "top-center", pos: [-115, -582], pivot: [0.5, 1], rect_size: [190, 88], font_size: 24 });
button("ScreenRoot/Window/Left/NextButton", "다음", { anchor: "top-center", pos: [115, -582], pivot: [0.5, 1], rect_size: [190, 88], font_size: 24 });
b.textInput("ScreenRoot/Window/Left/RenameInput", {
  anchor: "top-center", pos: [-75, -676], pivot: [0.5, 1], rect_size: [270, 88], text: "", placeholder: "새 이름 (2~12자)", char_limit: 24,
  font_size: 24, color: "#4E321D", bg_color: "#FFFFFF", alpha: 1, line_type: 1,
});
b.patchComponent("ScreenRoot/Window/Left/RenameInput", "MOD.Core.TextGUIRendererComponent", {
  Font: "Maple", BestFit: true, MinSize: 20, MaxSize: 24, Overflow: 2,
  Padding: { left: 16, right: 16, top: 8, bottom: 8 },
});
button("ScreenRoot/Window/Left/RenameButton", "이름 변경", { anchor: "top-center", pos: [150, -676], pivot: [0.5, 1], rect_size: [160, 88], font_size: 22, image_ruid: R.ok });

button("ScreenRoot/Window/Center/CareerTabButton", "성장 기록", { anchor: "top-center", pos: [-185, -55], rect_size: [170, 88], font_size: 23, image_ruid: R.ok });
button("ScreenRoot/Window/Center/BondTabButton", "유대", { anchor: "top-center", pos: [0, -55], rect_size: [170, 88], font_size: 23 });
button("ScreenRoot/Window/Center/HallTabButton", "명예의 전당", { anchor: "top-center", pos: [185, -55], rect_size: [170, 88], font_size: 23 });
text("ScreenRoot/Window/Center/DetailText", "탐험 기록을 불러오는 중입니다.", {
  anchor: "top-center", pos: [0, -160], rect_size: [520, 350], pivot: [0.5, 1], size: 25,
  color: "#4E321D", overflow: 2, best_fit: false, min_size: 23,
});
button("ScreenRoot/Window/Center/InteractButton", "오늘 대화하기", { pos: [0, -205], rect_size: [340, 88], font_size: 26, image_ruid: R.ok });
text("ScreenRoot/Window/Center/StatusText", "서버에서 대원 정보를 확인합니다.", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [520, 96], size: 23, color: "#6B3C20", overflow: 2,
});

text("ScreenRoot/Window/Right/AppearanceTitle", "외형 미리보기", { anchor: "top-center", pos: [0, -10], rect_size: [440, 42], size: 29, bold: true, color: "#5B351B" });
appearanceRow("ScreenRoot/Window/Right/HairPartRow", "헤어", -108, -58, 20);
appearanceRow("ScreenRoot/Window/Right/FacePartRow", "얼굴", 108, -58, 21);
appearanceRow("ScreenRoot/Window/Right/CapRow", "모자", -108, -146, 12);
appearanceRow("ScreenRoot/Window/Right/CapeRow", "망토", 108, -146, 13);
appearanceRow("ScreenRoot/Window/Right/CoatRow", "상의", -108, -234, 14);
appearanceRow("ScreenRoot/Window/Right/LongcoatRow", "한벌옷", 108, -234, 15);
appearanceRow("ScreenRoot/Window/Right/PantsRow", "하의", -108, -322, 16);
appearanceRow("ScreenRoot/Window/Right/GloveRow", "장갑", 108, -322, 17);
appearanceRow("ScreenRoot/Window/Right/ShoesRow", "신발", -108, -410, 18);
appearanceRow("ScreenRoot/Window/Right/WingPartRow", "날개", 108, -410, 22);
button("ScreenRoot/Window/Right/SaveAppearanceButton", "외형 변경하기", { anchor: "top-center", pos: [0, -500], rect_size: [390, 88], font_size: 25, image_ruid: R.ok });
button("ScreenRoot/Window/Right/PersonalityKeepButton", "기존 성격 유지", { anchor: "top-center", pos: [-105, -590], rect_size: [195, 88], font_size: 22 });
button("ScreenRoot/Window/Right/PersonalityApplyButton", "새 성격 선택", { anchor: "top-center", pos: [105, -590], rect_size: [195, 88], font_size: 22, image_ruid: R.ok });
button("ScreenRoot/Window/Right/InstructorCycleButton", "교관 성향 후보", { anchor: "top-center", pos: [-105, -680], rect_size: [195, 88], font_size: 22 });
button("ScreenRoot/Window/Right/InstructorConfirmButton", "교관 성향 확정", { anchor: "top-center", pos: [105, -680], rect_size: [195, 88], font_size: 22, image_ruid: R.ok });

b.empty("ScreenRoot/AppearanceConfirm", { anchor: "stretch", enable: false });
b.patch("ScreenRoot/AppearanceConfirm", { display_order: 2500 });
b.panel("ScreenRoot/AppearanceConfirm/Dim", {
  anchor: "stretch", image_ruid: R.dim, color: "#000000", alpha: 0.55, raycast: true,
});
b.sprite("ScreenRoot/AppearanceConfirm/Panel", {
  pos: [0, 0], rect_size: [720, 380], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true,
});
text("ScreenRoot/AppearanceConfirm/Panel/Owned", "보유 0", {
  anchor: "top-right", pos: [-24, -24], rect_size: [240, 48], size: 24, bold: true,
  alignment: 5, color: "#E87820",
});
text("ScreenRoot/AppearanceConfirm/Panel/Message", "외형을 변경하시겠습니까?", {
  anchor: "middle-center", pos: [0, 24], rect_size: [640, 140], size: 28, bold: true,
  color: "#4E321D", overflow: 0,
});
button("ScreenRoot/AppearanceConfirm/Panel/YesButton", "예", {
  anchor: "bottom-center", pos: [-150, 28], rect_size: [240, 88], font_size: 28, image_ruid: R.ok,
});
button("ScreenRoot/AppearanceConfirm/Panel/NoButton", "아니요", {
  anchor: "bottom-center", pos: [150, 28], rect_size: [240, 88], font_size: 28,
});

b.sprite("ScreenRoot/PersonalityTooltip", {
  pos: [-30, -120], rect_size: [520, 360], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: false, enable: false,
});
b.patch("ScreenRoot/PersonalityTooltip", { display_order: 3000 });
text("ScreenRoot/PersonalityTooltip/Title", "성격 특성", {
  anchor: "top-center", pos: [0, -25], rect_size: [460, 42], size: 27, bold: true,
  color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2, raycast: false,
});
text("ScreenRoot/PersonalityTooltip/Description", "성격 설명을 불러오는 중입니다.", {
  anchor: "top-center", pos: [0, -75], rect_size: [460, 80], size: 23, color: "#5B351B", overflow: 2, best_fit: false, raycast: false,
});
b.panel("ScreenRoot/PersonalityTooltip/Divider", {
  anchor: "top-center", pos: [0, -165], rect_size: [460, 3], color: "#B88E5E", alpha: 0.8, raycast: false,
});
text("ScreenRoot/PersonalityTooltip/Effects", "• 적용 효과", {
  anchor: "top-center", pos: [0, -180], rect_size: [460, 160], size: 22, color: "#2E5C38", overflow: 2, best_fit: false, bold: true, raycast: false,
});

b.write(UI_PATH, {
  lint: true, strict: true, lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/Window/CloseButton",
      AvatarPreview: "ScreenRoot/Window/Left/AvatarPreview", NameText: "ScreenRoot/Window/Left/NameText",
      CharacterInfoText: "ScreenRoot/Window/Left/CharacterInfoText",
      PersonalityBadge: "ScreenRoot/Window/Left/PersonalityBadge",
      RosterText: "ScreenRoot/Window/Left/RosterText",
      RenameInput: "ScreenRoot/Window/Left/RenameInput", RenameButton: "ScreenRoot/Window/Left/RenameButton",
      PrevButton: "ScreenRoot/Window/Left/PrevButton", NextButton: "ScreenRoot/Window/Left/NextButton",
      CareerTabButton: "ScreenRoot/Window/Center/CareerTabButton", BondTabButton: "ScreenRoot/Window/Center/BondTabButton",
      HallTabButton: "ScreenRoot/Window/Center/HallTabButton", DetailText: "ScreenRoot/Window/Center/DetailText",
      InteractButton: "ScreenRoot/Window/Center/InteractButton", StatusText: "ScreenRoot/Window/Center/StatusText",
      HairPrevButton: "ScreenRoot/Window/Right/HairPartRow/Prev",
      HairNextButton: "ScreenRoot/Window/Right/HairPartRow/Next",
      HairValueText: "ScreenRoot/Window/Right/HairPartRow/Value",
      FacePrevButton: "ScreenRoot/Window/Right/FacePartRow/Prev",
      FaceNextButton: "ScreenRoot/Window/Right/FacePartRow/Next",
      FaceValueText: "ScreenRoot/Window/Right/FacePartRow/Value",
      CapPrevButton: "ScreenRoot/Window/Right/CapRow/Prev",
      CapNextButton: "ScreenRoot/Window/Right/CapRow/Next",
      CapValueText: "ScreenRoot/Window/Right/CapRow/Value",
      CoatPrevButton: "ScreenRoot/Window/Right/CoatRow/Prev",
      CoatNextButton: "ScreenRoot/Window/Right/CoatRow/Next",
      CoatValueText: "ScreenRoot/Window/Right/CoatRow/Value",
      LongcoatPrevButton: "ScreenRoot/Window/Right/LongcoatRow/Prev",
      LongcoatNextButton: "ScreenRoot/Window/Right/LongcoatRow/Next",
      LongcoatValueText: "ScreenRoot/Window/Right/LongcoatRow/Value",
      PantsPrevButton: "ScreenRoot/Window/Right/PantsRow/Prev",
      PantsNextButton: "ScreenRoot/Window/Right/PantsRow/Next",
      PantsValueText: "ScreenRoot/Window/Right/PantsRow/Value",
      GlovePrevButton: "ScreenRoot/Window/Right/GloveRow/Prev",
      GloveNextButton: "ScreenRoot/Window/Right/GloveRow/Next",
      GloveValueText: "ScreenRoot/Window/Right/GloveRow/Value",
      ShoesPrevButton: "ScreenRoot/Window/Right/ShoesRow/Prev",
      ShoesNextButton: "ScreenRoot/Window/Right/ShoesRow/Next",
      ShoesValueText: "ScreenRoot/Window/Right/ShoesRow/Value",
      CapePrevButton: "ScreenRoot/Window/Right/CapeRow/Prev",
      CapeNextButton: "ScreenRoot/Window/Right/CapeRow/Next",
      CapeValueText: "ScreenRoot/Window/Right/CapeRow/Value",
      WingPrevButton: "ScreenRoot/Window/Right/WingPartRow/Prev",
      WingNextButton: "ScreenRoot/Window/Right/WingPartRow/Next",
      WingValueText: "ScreenRoot/Window/Right/WingPartRow/Value",
      SaveAppearanceButton: "ScreenRoot/Window/Right/SaveAppearanceButton",
      AppearanceConfirmPopup: "ScreenRoot/AppearanceConfirm",
      AppearanceConfirmOwnedText: "ScreenRoot/AppearanceConfirm/Panel/Owned",
      AppearanceConfirmMessage: "ScreenRoot/AppearanceConfirm/Panel/Message",
      AppearanceConfirmYesButton: "ScreenRoot/AppearanceConfirm/Panel/YesButton",
      AppearanceConfirmNoButton: "ScreenRoot/AppearanceConfirm/Panel/NoButton",
      PersonalityKeepButton: "ScreenRoot/Window/Right/PersonalityKeepButton",
      PersonalityApplyButton: "ScreenRoot/Window/Right/PersonalityApplyButton",
      PersonalityTooltip: "ScreenRoot/PersonalityTooltip",
      PersonalityTooltipTitle: "ScreenRoot/PersonalityTooltip/Title",
      PersonalityTooltipDescription: "ScreenRoot/PersonalityTooltip/Description",
      PersonalityTooltipEffects: "ScreenRoot/PersonalityTooltip/Effects",
      InstructorCycleButton: "ScreenRoot/Window/Right/InstructorCycleButton",
      InstructorConfirmButton: "ScreenRoot/Window/Right/InstructorConfirmButton",
    },
  },
});

console.log(JSON.stringify({ output: UI_PATH, entities: b.listEntities().length }));
