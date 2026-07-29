const fs = require("fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};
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
  button(path, "", { anchor: "top-right", pos: [-58, -54], rect_size: [88, 88], image_ruid: R.close, alpha: 0 });
  b.sprite(`${path}/Icon`, { rect_size: [46, 46], image_ruid: R.close, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patch(path, { display_order: 1000 });
  b.patch(`${path}/Icon`, { display_order: 1001 });
}

button("OpenButton", "대원 기록", { anchor: "bottom-left", pos: [210, 72], rect_size: [230, 88], image_ruid: R.ok, enable: false });
b.patch("OpenButton", { display_order: 1500 });

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dim", { anchor: "stretch", color: "#080604", alpha: 0.9, raycast: true });
b.sprite("ScreenRoot/Window", { pos: [0, -90], rect_size: [1660, 900], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true });
text("ScreenRoot/Window/Title", "대원 기록 · 관계 · 외형", {
  anchor: "top-center", pos: [0, -42], rect_size: [1100, 64], size: 42, bold: true,
  color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3, min_size: 34,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
closeButton("ScreenRoot/Window/CloseButton");

b.panel("ScreenRoot/Window/Left", { pos: [-550, -15], rect_size: [480, 780], color: "#FFF1CF", alpha: 1, raycast: true });
b.panel("ScreenRoot/Window/Center", { pos: [0, -15], rect_size: [570, 780], color: "#F7E6BF", alpha: 1, raycast: true });
b.panel("ScreenRoot/Window/Right", { pos: [555, -15], rect_size: [500, 780], color: "#FFF1CF", alpha: 1, raycast: true });

b.avatar("ScreenRoot/Window/Left/AvatarPreview", {
  anchor: "top-center", pos: [0, -95], pivot: [0.5, 1], rect_size: [330, 350], preserve_avatar: 1, raycast: false,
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
text("ScreenRoot/Window/Left/CharacterInfoText", "Lv.1 · 승급 0", { anchor: "top-center", pos: [0, -448], rect_size: [420, 82], size: 25, color: "#5B351B" });
text("ScreenRoot/Window/Left/RosterText", "보유 0 / 15", { anchor: "middle-center", pos: [0, -165], pivot: [0.5, 0.5], rect_size: [420, 45], size: 23, color: "#6B4B2A" });
button("ScreenRoot/Window/Left/PrevButton", "이전", { pos: [-115, -230], rect_size: [190, 88], font_size: 24 });
button("ScreenRoot/Window/Left/NextButton", "다음", { pos: [115, -230], rect_size: [190, 88], font_size: 24 });
b.textInput("ScreenRoot/Window/Left/RenameInput", {
  pos: [-75, -330], rect_size: [270, 88], text: "", placeholder: "새 이름 (2~12자)", char_limit: 24,
  font_size: 24, color: "#4E321D", bg_color: "#FFFFFF", alpha: 1, line_type: 1,
});
b.patchComponent("ScreenRoot/Window/Left/RenameInput", "MOD.Core.TextGUIRendererComponent", {
  Font: "Maple", BestFit: true, MinSize: 20, MaxSize: 24, Overflow: 2,
  Padding: { left: 16, right: 16, top: 8, bottom: 8 },
});
button("ScreenRoot/Window/Left/RenameButton", "이름 변경", { pos: [150, -330], rect_size: [160, 88], font_size: 22, image_ruid: R.ok });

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

text("ScreenRoot/Window/Right/AppearanceTitle", "외형 미리보기", { anchor: "top-center", pos: [0, -48], rect_size: [420, 50], size: 29, bold: true, color: "#5B351B" });
button("ScreenRoot/Window/Right/HairButton", "헤어 1 / 3", { anchor: "top-center", pos: [0, -105], rect_size: [390, 88], font_size: 24 });
button("ScreenRoot/Window/Right/FaceButton", "얼굴 1 / 3", { anchor: "top-center", pos: [0, -200], rect_size: [390, 88], font_size: 24 });
button("ScreenRoot/Window/Right/OutfitButton", "복장 1 / 3", { anchor: "top-center", pos: [0, -295], rect_size: [390, 88], font_size: 24 });
button("ScreenRoot/Window/Right/SaveAppearanceButton", "외형 저장 · 토큰 1", { anchor: "top-center", pos: [0, -390], rect_size: [390, 88], font_size: 25, image_ruid: R.ok });
button("ScreenRoot/Window/Right/PersonalityKeepButton", "기존 성격 유지", { anchor: "top-center", pos: [-105, -485], rect_size: [195, 88], font_size: 22 });
button("ScreenRoot/Window/Right/PersonalityApplyButton", "새 성격 선택", { anchor: "top-center", pos: [105, -485], rect_size: [195, 88], font_size: 22, image_ruid: R.ok });
button("ScreenRoot/Window/Right/InstructorCycleButton", "교관 성향 후보", { anchor: "top-center", pos: [-105, -580], rect_size: [195, 88], font_size: 22 });
button("ScreenRoot/Window/Right/InstructorConfirmButton", "교관 성향 확정", { anchor: "top-center", pos: [105, -580], rect_size: [195, 88], font_size: 22, image_ruid: R.ok });
button("ScreenRoot/Window/Right/InstantScoutButton", "스카우트 즉시 완료", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -675], rect_size: [390, 88], font_size: 25, image_ruid: R.ok });

b.write(UI_PATH, {
  lint: true, strict: true, lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua",
    props: {
      OpenButton: "OpenButton", ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/Window/CloseButton",
      AvatarPreview: "ScreenRoot/Window/Left/AvatarPreview", NameText: "ScreenRoot/Window/Left/NameText",
      CharacterInfoText: "ScreenRoot/Window/Left/CharacterInfoText", RosterText: "ScreenRoot/Window/Left/RosterText",
      RenameInput: "ScreenRoot/Window/Left/RenameInput", RenameButton: "ScreenRoot/Window/Left/RenameButton",
      PrevButton: "ScreenRoot/Window/Left/PrevButton", NextButton: "ScreenRoot/Window/Left/NextButton",
      CareerTabButton: "ScreenRoot/Window/Center/CareerTabButton", BondTabButton: "ScreenRoot/Window/Center/BondTabButton",
      HallTabButton: "ScreenRoot/Window/Center/HallTabButton", DetailText: "ScreenRoot/Window/Center/DetailText",
      InteractButton: "ScreenRoot/Window/Center/InteractButton", StatusText: "ScreenRoot/Window/Center/StatusText",
      HairButton: "ScreenRoot/Window/Right/HairButton", FaceButton: "ScreenRoot/Window/Right/FaceButton",
      OutfitButton: "ScreenRoot/Window/Right/OutfitButton", SaveAppearanceButton: "ScreenRoot/Window/Right/SaveAppearanceButton",
      PersonalityKeepButton: "ScreenRoot/Window/Right/PersonalityKeepButton",
      PersonalityApplyButton: "ScreenRoot/Window/Right/PersonalityApplyButton",
      InstructorCycleButton: "ScreenRoot/Window/Right/InstructorCycleButton",
      InstructorConfirmButton: "ScreenRoot/Window/Right/InstructorConfirmButton",
      InstantScoutButton: "ScreenRoot/Window/Right/InstantScoutButton",
    },
  },
});

console.log(JSON.stringify({ output: UI_PATH, entities: b.listEntities().length }));
