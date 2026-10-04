"use strict";

const path = require("node:path");
const { UIBuilder } = require(path.join(process.cwd(), "tools/msw/builders/lib/project_ui_builder.cjs"));
const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const UI_PATH = "ui/MagicEngravingUI.ui";
const b = new UIBuilder("MagicEngravingUI");

function text(nodePath, value, options = {}) {
  const size = options.size || 24;
  b.text(nodePath, value, {
    size,
    color: options.color || C.cream,
    bestfit: options.best_fit || false,
    min_size: options.min_size || Math.min(18, size),
    max_size: options.max_size || size,
    overflow: options.overflow === undefined ? 2 : options.overflow,
    ...options,
  });
  b.patchComponent(nodePath, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: options.best_fit || false,
    MinSize: options.min_size || Math.min(18, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 2 : options.overflow,
  });
}

function localizedText(nodePath, localeKey, options = {}) {
  text(nodePath, localeKey, options);
  b.patchComponent(nodePath, "MOD.Core.TextGUIRendererComponent", { IsLocalizationKey: true });
}

function button(nodePath, value, options = {}) {
  const fontSize = options.font_size || 24;
  b.button(nodePath, value, {
    rect_size: [200, 64],
    font_size: fontSize,
    image_ruid: options.image_ruid || R.button,
    bg_color: options.bg_color || C.white,
    alpha: options.alpha === undefined ? 1 : options.alpha,
    color: options.color || (options.image_ruid === R.primary || options.image_ruid === R.ok ? C.cream : C.ink),
    ...options,
  });
  b.patchComponent(nodePath, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: options.best_fit || true,
    MinSize: options.min_size || Math.min(18, fontSize),
    MaxSize: options.max_size || fontSize,
    Overflow: 2,
    Padding: { left: 10, right: 10, top: 6, bottom: 6 },
  });
}

function localizedButton(nodePath, localeKey, options = {}) {
  button(nodePath, localeKey, options);
  b.patchComponent(nodePath, "MOD.Core.TextGUIRendererComponent", { IsLocalizationKey: true });
}

// Fullscreen ScreenRoot & Dimmer
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dimmer", { anchor: "stretch", color: "#080604", alpha: 0.88, raycast: true });

// Main Window (1420 x 820)
b.sprite("ScreenRoot/Window", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [1420, 820],
  image_ruid: R.modal, color: C.white, alpha: 1, raycast: true
});

// Title & Close Button
localizedText("ScreenRoot/Window/Title", "ui.engraving.title", {
  anchor: "top-center", pos: [0, -32], rect_size: [600, 48], size: 34, bold: true, color: C.cream,
  outline: true, outline_color: "#4A2E18", outline_width: 2, alignment: 4
});

localizedButton("ScreenRoot/Window/CloseButton", "ui.engraving.btn_close", {
  anchor: "top-right", pos: [-110, -32], rect_size: [160, 56], image_ruid: R.secondary, font_size: 22
});

text("ScreenRoot/Window/MesoBalanceText", "보유 메소: 0", {
  anchor: "top-left", pos: [40, -38], rect_size: [320, 36], size: 20, bold: true, color: C.gold, alignment: 3
});

text("ScreenRoot/Window/StatusText", "", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [1320, 36], size: 20, color: C.cream, alignment: 4, best_fit: true, min_size: 16
});

// ==========================================
// Left Pane: Equipment List Panel (width 648, height 680)
// ==========================================
b.panel("ScreenRoot/Window/EquipmentPanel", {
  anchor: "middle-left", pos: [24, -10], rect_size: [648, 680], color: "#161B26", alpha: 0.95, raycast: true
});

localizedText("ScreenRoot/Window/EquipmentPanel/Title", "ui.engraving.equipment_list", {
  anchor: "top-center", pos: [0, -16], rect_size: [600, 32], size: 22, bold: true, color: C.gold, alignment: 4
});

// 4-Column GridView for equipment selection
b.gridView("ScreenRoot/Window/EquipmentPanel/EquipmentGrid", {
  anchor: "top-center", pos: [0, -56], rect_size: [608, 600],
  color: "#161B26", alpha: 0, raycast: true,
  total_count: 0,
  cell_size: { x: 120, y: 120 },
  fixed_count: 4,
  fixed_type: 0,
  spacing: { x: 16, y: 16 },
  padding: [32, 32, 16, 16],
  use_scroll: true,
  scroll_bar_visible: 1,
  scroll_bar_thickness: 16
});

// ItemTemplate inside EquipmentGrid
const templatePath = "ScreenRoot/Window/EquipmentPanel/EquipmentGrid/ItemTemplate";
button(templatePath, "", {
  anchor: "top-left", pos: [0, 0], rect_size: [120, 120],
  image_ruid: R.itemSlot, bg_color: C.white, alpha: 1, enable: false
});

b.sprite(`${templatePath}/Icon`, {
  anchor: "middle-center", pos: [0, 8], rect_size: [84, 84],
  image_ruid: R.itemSlot, color: "#FFFFFF", alpha: 1, raycast: false
});
b.patchComponent(`${templatePath}/Icon`, "MOD.Core.SpriteGUIRendererComponent", {
  Type: 0,
  PreserveSprite: 1,
  Color: { r: 1, g: 1, b: 1, a: 1 }
});

text(`${templatePath}/LevelSlotText`, "무기 | Lv.1", {
  anchor: "bottom-center", pos: [0, 6], rect_size: [110, 22],
  size: 13, bold: true, color: C.cream, alignment: 4
});

b.panel(`${templatePath}/EquippedBadge`, {
  anchor: "top-right", pos: [-6, -6], rect_size: [48, 22],
  color: "#2E5C38", alpha: 0.95, enable: false
});
text(`${templatePath}/EquippedBadge/Label`, "장착", {
  anchor: "stretch", pos: [0, 0], size: 12, bold: true, color: C.cream, alignment: 4
});

b.sprite(`${templatePath}/HighlightBorder`, {
  anchor: "stretch", pos: [0, 0], image_ruid: R.select, color: C.gold, enable: false, raycast: false
});

localizedText("ScreenRoot/Window/EquipmentPanel/EmptyText", "ui.engraving.no_scrolls", {
  anchor: "middle-center", pos: [0, 0], rect_size: [500, 40], size: 20, color: C.muted, alignment: 4, enable: false
});

// ==========================================
// Right Pane: Detail & Sockets Panel (width 704, height 680)
// ==========================================
b.panel("ScreenRoot/Window/DetailPanel", {
  anchor: "middle-right", pos: [-24, -10], rect_size: [704, 680], color: "#161B26", alpha: 0.95, raycast: true
});

// Upper: Stat Section (height 200, width 664)
b.panel("ScreenRoot/Window/DetailPanel/StatSection", {
  anchor: "top-center", pos: [0, -16], rect_size: [664, 200], color: "#222A38", alpha: 0.95, raycast: true
});

b.sprite("ScreenRoot/Window/DetailPanel/StatSection/EquipmentIcon", {
  anchor: "top-left", pos: [20, -20], rect_size: [72, 72], image_ruid: R.itemSlot, color: "#FFFFFF", alpha: 1, raycast: false
});
b.patchComponent("ScreenRoot/Window/DetailPanel/StatSection/EquipmentIcon", "MOD.Core.SpriteGUIRendererComponent", {
  Type: 0,
  PreserveSprite: 1,
  Color: { r: 1, g: 1, b: 1, a: 1 }
});

text("ScreenRoot/Window/DetailPanel/StatSection/EquipmentName", "선택된 장비 없음", {
  anchor: "top-left", pos: [105, -20], rect_size: [360, 32], size: 24, bold: true, color: C.cream, alignment: 3
});

text("ScreenRoot/Window/DetailPanel/StatSection/EquipmentSlot", "부위: -", {
  anchor: "top-left", pos: [105, -54], rect_size: [360, 24], size: 17, color: C.muted, alignment: 3
});

text("ScreenRoot/Window/DetailPanel/StatSection/EquipmentStats", "기본 능력치 정보", {
  anchor: "top-left", pos: [20, -96], rect_size: [624, 90], size: 17, color: C.cream, alignment: 0
});

// Middle: 3 Sockets Section (height 320, width 664)
b.empty("ScreenRoot/Window/DetailPanel/SocketSection", {
  anchor: "top-center", pos: [0, -230], rect_size: [664, 320]
});

for (let i = 1; i <= 3; i++) {
  const rowPath = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}`;
  const y = -((i - 1) * 100);
  b.empty(rowPath, { anchor: "top-center", pos: [0, y], rect_size: [664, 92] });

  button(`${rowPath}/Button`, "", {
    anchor: "stretch", pos: [0, 0], image_ruid: R.secondary, bg_color: C.white, alpha: 1
  });

  localizedText(`${rowPath}/Label`, `ui.engraving.socket_${i}`, {
    anchor: "middle-left", pos: [16, 0], rect_size: [100, 32], size: 20, bold: true, color: C.gold, alignment: 3
  });

  b.sprite(`${rowPath}/Icon`, {
    anchor: "middle-left", pos: [126, 0], rect_size: [48, 48], image_ruid: R.itemSlot, color: "#FFFFFF", alpha: 1, raycast: false
  });

  text(`${rowPath}/OptionText`, "빈 소켓", {
    anchor: "top-left", pos: [186, -12], rect_size: [460, 30], size: 21, bold: true, color: C.cream, alignment: 3
  });

  text(`${rowPath}/DetailText`, "각인 주문서를 사용해 새로운 효과를 부여하세요.", {
    anchor: "bottom-left", pos: [186, 12], rect_size: [460, 26], size: 15, color: C.muted, alignment: 3
  });

  b.sprite(`${rowPath}/HighlightBorder`, {
    anchor: "stretch", pos: [0, 0], image_ruid: R.select, color: C.gold, enable: false, raycast: false
  });
}

// Lower: Action Buttons Row (width 664)
b.empty("ScreenRoot/Window/DetailPanel/ButtonSection", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [664, 80]
});

localizedButton("ScreenRoot/Window/DetailPanel/ButtonSection/ChangeOptionButton", "ui.engraving.button_change_option", {
  anchor: "middle-center", pos: [-164, 0], rect_size: [304, 68], image_ruid: R.primary, font_size: 24
});

localizedButton("ScreenRoot/Window/DetailPanel/ButtonSection/RefineValueButton", "ui.engraving.button_refine_value", {
  anchor: "middle-center", pos: [164, 0], rect_size: [304, 68], image_ruid: R.ok, font_size: 24
});

// ==========================================
// Action Overlay Panel (Option Change / Refine Workflow)
// Sits on top of the Right Detail Pane (width 704)
// ==========================================
b.panel("ScreenRoot/Window/ActionPanel", {
  anchor: "middle-right", pos: [-24, -10], rect_size: [704, 680], color: "#141822", alpha: 0.98, enable: false, raycast: true
});

button("ScreenRoot/Window/ActionPanel/CloseButton", "X", {
  anchor: "top-right", pos: [-20, -18], rect_size: [52, 52], font_size: 26, bg_color: "#3A1E24"
});

text("ScreenRoot/Window/ActionPanel/HeaderTitle", "마법 각인 효과 변경", {
  anchor: "top-center", pos: [0, -18], rect_size: [500, 36], size: 26, bold: true, color: C.gold, alignment: 4
});

// Current Socket Summary Bar (width 664)
b.panel("ScreenRoot/Window/ActionPanel/CurrentSocketSummary", {
  anchor: "top-center", pos: [0, -64], rect_size: [664, 48], color: "#1E2634", alpha: 0.95, raycast: true
});
text("ScreenRoot/Window/ActionPanel/CurrentSocketSummary/Text", "선택 소켓: 1 [빈 소켓]", {
  anchor: "middle-left", pos: [20, 0], rect_size: [624, 32], size: 20, bold: true, color: C.cream, alignment: 3
});

// Probability & Option Pool Info Pane (height 230, width 664)
b.panel("ScreenRoot/Window/ActionPanel/RateInfoPanel", {
  anchor: "top-center", pos: [0, -122], rect_size: [664, 230], color: "#18202C", alpha: 0.9, raycast: true
});

localizedText("ScreenRoot/Window/ActionPanel/RateInfoPanel/RateTitle", "ui.engraving.probability_title", {
  anchor: "top-left", pos: [20, -12], rect_size: [360, 26], size: 18, bold: true, color: C.gold, alignment: 3
});

text("ScreenRoot/Window/ActionPanel/RateInfoPanel/RateTableText", "T1: 20% | T2: 20% | T3: 15% | T4: 15% | T5: 10% | T6: 8% | T7: 6% | T8: 4% | T9: 2%", {
  anchor: "top-left", pos: [20, -42], rect_size: [624, 70], size: 14, color: C.cream, alignment: 0
});

localizedText("ScreenRoot/Window/ActionPanel/RateInfoPanel/PoolTitle", "ui.engraving.option_pool_title", {
  anchor: "top-left", pos: [20, -118], rect_size: [360, 26], size: 18, bold: true, color: C.gold, alignment: 3
});

text("ScreenRoot/Window/ActionPanel/RateInfoPanel/PoolText", "공격력, 마법공격력, 치명타확률, 공격속도, 명중률", {
  anchor: "top-left", pos: [20, -148], rect_size: [624, 70], size: 14, color: C.muted, alignment: 0
});

// Option Change Action Group (width 664)
b.empty("ScreenRoot/Window/ActionPanel/OptionChangeGroup", {
  anchor: "top-center", pos: [0, -366], rect_size: [664, 290], enable: false
});

button("ScreenRoot/Window/ActionPanel/OptionChangeGroup/ScrollSlotButton", "+", {
  anchor: "top-left", pos: [30, -15], rect_size: [88, 88], image_ruid: R.itemSlot, font_size: 42, color: C.gold
});

b.sprite("ScreenRoot/Window/ActionPanel/OptionChangeGroup/SelectedScrollIcon", {
  anchor: "top-left", pos: [34, -19], rect_size: [80, 80], image_ruid: R.itemSlot, enable: false, raycast: false
});

text("ScreenRoot/Window/ActionPanel/OptionChangeGroup/SelectedScrollName", "주문서를 선택해주세요 (+ 클릭)", {
  anchor: "top-left", pos: [135, -20], rect_size: [500, 30], size: 21, bold: true, color: C.cream, alignment: 3
});

text("ScreenRoot/Window/ActionPanel/OptionChangeGroup/SelectedScrollDesc", "보유한 마법 각인 주문서 목록에서 각인할 주문서를 선택합니다.", {
  anchor: "top-left", pos: [135, -56], rect_size: [500, 48], size: 16, color: C.muted, alignment: 0
});

localizedButton("ScreenRoot/Window/ActionPanel/OptionChangeGroup/ExecuteChangeButton", "ui.engraving.execute_change", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [340, 72], image_ruid: R.primary, font_size: 26
});

// Refine Value Action Group (width 664)
b.empty("ScreenRoot/Window/ActionPanel/RefineGroup", {
  anchor: "top-center", pos: [0, -366], rect_size: [664, 290], enable: false
});

b.sprite("ScreenRoot/Window/ActionPanel/RefineGroup/StoneIcon", {
  anchor: "top-left", pos: [30, -15], rect_size: [88, 88], image_ruid: "80ae453a13c34001a39af0a777c2c0b5", raycast: false
});

text("ScreenRoot/Window/ActionPanel/RefineGroup/StoneCountText", "정제석: 1 / 1", {
  anchor: "top-left", pos: [135, -20], rect_size: [500, 30], size: 21, bold: true, color: C.cream, alignment: 3
});

text("ScreenRoot/Window/ActionPanel/RefineGroup/StoneDescText", "선택된 소켓의 옵션 종류는 유지되고 수치(티어)만 재설정됩니다.", {
  anchor: "top-left", pos: [135, -56], rect_size: [500, 48], size: 16, color: C.muted, alignment: 0
});

// Meso 10000 Protection Checkbox Row
button("ScreenRoot/Window/ActionPanel/RefineGroup/ProtectCheckbox", "", {
  anchor: "top-left", pos: [135, -120], rect_size: [40, 40], image_ruid: R.itemSlot
});

b.sprite("ScreenRoot/Window/ActionPanel/RefineGroup/ProtectCheckmark", {
  anchor: "top-left", pos: [137, -122], rect_size: [36, 36], image_ruid: R.check, color: C.green, enable: false, raycast: false
});

localizedText("ScreenRoot/Window/ActionPanel/RefineGroup/ProtectLabel", "ui.engraving.protect_label", {
  anchor: "top-left", pos: [185, -124], rect_size: [460, 34], size: 19, bold: true, color: C.gold, alignment: 3
});

localizedText("ScreenRoot/Window/ActionPanel/RefineGroup/ProtectHelpText", "ui.engraving.protect_help", {
  anchor: "top-left", pos: [185, -154], rect_size: [460, 24], size: 14, color: C.muted, alignment: 3
});

localizedButton("ScreenRoot/Window/ActionPanel/RefineGroup/ExecuteRefineButton", "ui.engraving.execute_refine", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [340, 72], image_ruid: R.ok, font_size: 26
});

// ==========================================
// Scroll Picker Popup (Center Modal)
// ==========================================
b.panel("ScreenRoot/ScrollPickerPopup", {
  anchor: "stretch", color: "#000000", alpha: 0.7, enable: false, raycast: true
});

b.sprite("ScreenRoot/ScrollPickerPopup/Window", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [900, 620],
  image_ruid: R.modal, color: C.white, alpha: 1, raycast: true
});

localizedText("ScreenRoot/ScrollPickerPopup/Window/Title", "ui.engraving.scroll_picker_title", {
  anchor: "top-center", pos: [0, -28], rect_size: [500, 40], size: 28, bold: true, color: C.cream,
  outline: true, outline_color: "#4A2E18", outline_width: 2, alignment: 4
});

button("ScreenRoot/ScrollPickerPopup/Window/CloseButton", "X", {
  anchor: "top-right", pos: [-24, -24], rect_size: [52, 52], font_size: 26, bg_color: "#3A1E24"
});

b.panel("ScreenRoot/ScrollPickerPopup/Window/GridContainer", {
  anchor: "top-center", pos: [0, -80], rect_size: [840, 340], color: "#161B26", alpha: 0.95, raycast: true
});

for (let i = 1; i <= 8; i++) {
  const col = (i - 1) % 4;
  const row = Math.floor((i - 1) / 4);
  const x = -300 + col * 200;
  const y = -20 - row * 150;
  const itemPath = `ScreenRoot/ScrollPickerPopup/Window/GridContainer/Item${i}`;

  b.empty(itemPath, { anchor: "top-center", pos: [x, y], rect_size: [180, 130] });

  button(`${itemPath}/Button`, "", {
    anchor: "stretch", pos: [0, 0], image_ruid: R.itemSlot, bg_color: C.white, alpha: 1
  });

  b.sprite(`${itemPath}/Icon`, {
    anchor: "top-center", pos: [0, -12], rect_size: [56, 56], image_ruid: R.itemSlot, raycast: false
  });

  text(`${itemPath}/NameText`, `주문서 ${i}`, {
    anchor: "top-center", pos: [0, -74], rect_size: [170, 24], size: 15, bold: true, color: C.cream, alignment: 4
  });

  text(`${itemPath}/CountText`, `x1`, {
    anchor: "bottom-center", pos: [0, 6], rect_size: [170, 20], size: 14, color: C.gold, alignment: 4
  });

  b.sprite(`${itemPath}/HighlightBorder`, {
    anchor: "stretch", pos: [0, 0], image_ruid: R.select, color: C.gold, enable: false, raycast: false
  });
}

localizedText("ScreenRoot/ScrollPickerPopup/Window/NoScrollsText", "ui.engraving.no_scrolls", {
  anchor: "middle-center", pos: [0, 0], rect_size: [500, 40], size: 22, color: C.muted, alignment: 4, enable: false
});

// Tooltip / Description Pane
b.panel("ScreenRoot/ScrollPickerPopup/Window/TooltipPanel", {
  anchor: "bottom-center", pos: [0, 96], rect_size: [840, 80], color: "#1A2230", alpha: 0.95, raycast: true
});

text("ScreenRoot/ScrollPickerPopup/Window/TooltipPanel/NameText", "선택된 주문서 정보", {
  anchor: "top-left", pos: [20, -10], rect_size: [800, 26], size: 18, bold: true, color: C.gold, alignment: 3
});

text("ScreenRoot/ScrollPickerPopup/Window/TooltipPanel/DescText", "마우스를 올리거나 클릭하면 주문서 효과를 확인하고 선택할 수 있습니다.", {
  anchor: "top-left", pos: [20, -38], rect_size: [800, 36], size: 15, color: C.cream, alignment: 0
});

localizedButton("ScreenRoot/ScrollPickerPopup/Window/SelectButton", "ui.engraving.select_scroll", {
  anchor: "bottom-center", pos: [0, 24], rect_size: [280, 60], image_ruid: R.primary, font_size: 24
});

// ==========================================
// Chaos Choice Popup (Previous vs Candidate Modal)
// ==========================================
b.panel("ScreenRoot/ChaosChoicePopup", {
  anchor: "stretch", color: "#000000", alpha: 0.82, enable: false, raycast: true
});

b.sprite("ScreenRoot/ChaosChoicePopup/Window", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [960, 580],
  image_ruid: R.modal, color: C.white, alpha: 1, raycast: true
});

localizedText("ScreenRoot/ChaosChoicePopup/Window/Title", "ui.engraving.chaos_choice_title", {
  anchor: "top-center", pos: [0, -28], rect_size: [600, 40], size: 30, bold: true, color: C.cream,
  outline: true, outline_color: "#4A2E18", outline_width: 2, alignment: 4
});

localizedText("ScreenRoot/ChaosChoicePopup/Window/Subtitle", "ui.engraving.chaos_choice_subtitle", {
  anchor: "top-center", pos: [0, -70], rect_size: [800, 30], size: 18, color: C.gold, alignment: 4
});

// Left Card: Previous Option
b.panel("ScreenRoot/ChaosChoicePopup/Window/PreviousCard", {
  anchor: "middle-center", pos: [-220, -20], rect_size: [380, 360], color: "#1C2433", alpha: 0.95, raycast: true
});

localizedText("ScreenRoot/ChaosChoicePopup/Window/PreviousCard/Title", "ui.engraving.chaos_previous_title", {
  anchor: "top-center", pos: [0, -18], rect_size: [340, 32], size: 22, bold: true, color: C.muted, alignment: 4
});

b.panel("ScreenRoot/ChaosChoicePopup/Window/PreviousCard/OptionBox", {
  anchor: "top-center", pos: [0, -64], rect_size: [340, 180], color: "#121722", alpha: 0.95, raycast: true
});

text("ScreenRoot/ChaosChoicePopup/Window/PreviousCard/OptionText", "기존 옵션", {
  anchor: "top-center", pos: [0, -24], rect_size: [300, 36], size: 24, bold: true, color: C.cream, alignment: 4
});

text("ScreenRoot/ChaosChoicePopup/Window/PreviousCard/DetailText", "옵션 세부 수치", {
  anchor: "top-center", pos: [0, -70], rect_size: [300, 80], size: 17, color: C.muted, alignment: 4
});

localizedButton("ScreenRoot/ChaosChoicePopup/Window/PreviousCard/KeepButton", "ui.engraving.chaos_keep_button", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [320, 68], image_ruid: R.secondary, font_size: 24
});

// Right Card: Candidate Option
b.panel("ScreenRoot/ChaosChoicePopup/Window/CandidateCard", {
  anchor: "middle-center", pos: [220, -20], rect_size: [380, 360], color: "#1C2433", alpha: 0.95, raycast: true
});

localizedText("ScreenRoot/ChaosChoicePopup/Window/CandidateCard/Title", "ui.engraving.chaos_candidate_title", {
  anchor: "top-center", pos: [0, -18], rect_size: [340, 32], size: 22, bold: true, color: C.gold, alignment: 4
});

b.panel("ScreenRoot/ChaosChoicePopup/Window/CandidateCard/OptionBox", {
  anchor: "top-center", pos: [0, -64], rect_size: [340, 180], color: "#121722", alpha: 0.95, raycast: true
});

text("ScreenRoot/ChaosChoicePopup/Window/CandidateCard/OptionText", "새로운 옵션", {
  anchor: "top-center", pos: [0, -24], rect_size: [300, 36], size: 24, bold: true, color: C.gold, alignment: 4
});

text("ScreenRoot/ChaosChoicePopup/Window/CandidateCard/DetailText", "옵션 세부 수치", {
  anchor: "top-center", pos: [0, -70], rect_size: [300, 80], size: 17, color: C.cream, alignment: 4
});

localizedButton("ScreenRoot/ChaosChoicePopup/Window/CandidateCard/ApplyButton", "ui.engraving.chaos_apply_button", {
  anchor: "bottom-center", pos: [0, 20], rect_size: [320, 68], image_ruid: R.primary, font_size: 24
});

// Bindings
const props = {
  ScreenRoot: "ScreenRoot",
  TitleText: "ScreenRoot/Window/Title",
  CloseButton: "ScreenRoot/Window/CloseButton",
  MesoBalanceText: "ScreenRoot/Window/MesoBalanceText",
  StatusText: "ScreenRoot/Window/StatusText",

  // Equipment List Panel
  EquipmentPanel: "ScreenRoot/Window/EquipmentPanel",
  EquipmentGrid: "ScreenRoot/Window/EquipmentPanel/EquipmentGrid",
  EquipmentItemTemplate: "ScreenRoot/Window/EquipmentPanel/EquipmentGrid/ItemTemplate",
  EquipmentEmptyText: "ScreenRoot/Window/EquipmentPanel/EmptyText",

  // Detail Stat Section
  DetailPanel: "ScreenRoot/Window/DetailPanel",
  EquipmentIcon: "ScreenRoot/Window/DetailPanel/StatSection/EquipmentIcon",
  EquipmentName: "ScreenRoot/Window/DetailPanel/StatSection/EquipmentName",
  EquipmentSlot: "ScreenRoot/Window/DetailPanel/StatSection/EquipmentSlot",
  EquipmentStats: "ScreenRoot/Window/DetailPanel/StatSection/EquipmentStats",

  // 3 Socket Rows
  ChangeOptionButton: "ScreenRoot/Window/DetailPanel/ButtonSection/ChangeOptionButton",
  RefineValueButton: "ScreenRoot/Window/DetailPanel/ButtonSection/RefineValueButton",

  // Action Panel
  ActionPanel: "ScreenRoot/Window/ActionPanel",
  ActionCloseButton: "ScreenRoot/Window/ActionPanel/CloseButton",
  ActionHeaderTitle: "ScreenRoot/Window/ActionPanel/HeaderTitle",
  CurrentSocketSummaryText: "ScreenRoot/Window/ActionPanel/CurrentSocketSummary/Text",
  RateTableText: "ScreenRoot/Window/ActionPanel/RateInfoPanel/RateTableText",
  PoolText: "ScreenRoot/Window/ActionPanel/RateInfoPanel/PoolText",

  // Option Change Group
  OptionChangeGroup: "ScreenRoot/Window/ActionPanel/OptionChangeGroup",
  ScrollSlotButton: "ScreenRoot/Window/ActionPanel/OptionChangeGroup/ScrollSlotButton",
  SelectedScrollIcon: "ScreenRoot/Window/ActionPanel/OptionChangeGroup/SelectedScrollIcon",
  SelectedScrollName: "ScreenRoot/Window/ActionPanel/OptionChangeGroup/SelectedScrollName",
  SelectedScrollDesc: "ScreenRoot/Window/ActionPanel/OptionChangeGroup/SelectedScrollDesc",
  ExecuteChangeButton: "ScreenRoot/Window/ActionPanel/OptionChangeGroup/ExecuteChangeButton",

  // Refine Group
  RefineGroup: "ScreenRoot/Window/ActionPanel/RefineGroup",
  StoneIcon: "ScreenRoot/Window/ActionPanel/RefineGroup/StoneIcon",
  StoneCountText: "ScreenRoot/Window/ActionPanel/RefineGroup/StoneCountText",
  StoneDescText: "ScreenRoot/Window/ActionPanel/RefineGroup/StoneDescText",
  ProtectCheckbox: "ScreenRoot/Window/ActionPanel/RefineGroup/ProtectCheckbox",
  ProtectCheckmark: "ScreenRoot/Window/ActionPanel/RefineGroup/ProtectCheckmark",
  ProtectLabel: "ScreenRoot/Window/ActionPanel/RefineGroup/ProtectLabel",
  ExecuteRefineButton: "ScreenRoot/Window/ActionPanel/RefineGroup/ExecuteRefineButton",

  // Scroll Picker Popup
  ScrollPickerPopup: "ScreenRoot/ScrollPickerPopup",
  ScrollPickerCloseButton: "ScreenRoot/ScrollPickerPopup/Window/CloseButton",
  ScrollPickerSelectButton: "ScreenRoot/ScrollPickerPopup/Window/SelectButton",
  ScrollPickerNoScrollsText: "ScreenRoot/ScrollPickerPopup/Window/NoScrollsText",
  TooltipNameText: "ScreenRoot/ScrollPickerPopup/Window/TooltipPanel/NameText",
  TooltipDescText: "ScreenRoot/ScrollPickerPopup/Window/TooltipPanel/DescText",

  // Chaos Choice Popup
  ChaosChoicePopup: "ScreenRoot/ChaosChoicePopup",
  ChaosPrevOptionText: "ScreenRoot/ChaosChoicePopup/Window/PreviousCard/OptionText",
  ChaosPrevDetailText: "ScreenRoot/ChaosChoicePopup/Window/PreviousCard/DetailText",
  ChaosKeepButton: "ScreenRoot/ChaosChoicePopup/Window/PreviousCard/KeepButton",
  ChaosCandOptionText: "ScreenRoot/ChaosChoicePopup/Window/CandidateCard/OptionText",
  ChaosCandDetailText: "ScreenRoot/ChaosChoicePopup/Window/CandidateCard/DetailText",
  ChaosApplyButton: "ScreenRoot/ChaosChoicePopup/Window/CandidateCard/ApplyButton",
};

for (let i = 1; i <= 3; i++) {
  props[`SocketRow${i}Button`] = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}/Button`;
  props[`SocketRow${i}Label`] = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}/Label`;
  props[`SocketRow${i}Icon`] = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}/Icon`;
  props[`SocketRow${i}Option`] = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}/OptionText`;
  props[`SocketRow${i}Detail`] = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}/DetailText`;
  props[`SocketRow${i}Highlight`] = `ScreenRoot/Window/DetailPanel/SocketSection/SocketRow${i}/HighlightBorder`;
}

for (let i = 1; i <= 8; i++) {
  props[`PickerItem${i}Button`] = `ScreenRoot/ScrollPickerPopup/Window/GridContainer/Item${i}/Button`;
  props[`PickerItem${i}Icon`] = `ScreenRoot/ScrollPickerPopup/Window/GridContainer/Item${i}/Icon`;
  props[`PickerItem${i}Name`] = `ScreenRoot/ScrollPickerPopup/Window/GridContainer/Item${i}/NameText`;
  props[`PickerItem${i}Count`] = `ScreenRoot/ScrollPickerPopup/Window/GridContainer/Item${i}/CountText`;
  props[`PickerItem${i}Highlight`] = `ScreenRoot/ScrollPickerPopup/Window/GridContainer/Item${i}/HighlightBorder`;
}

// Screen transitions cross-fade this root, including every child renderer.
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent", Enable: true,
  GroupAlpha: 1, Interactable: true, BlocksRaycasts: true,
});

require("./lib/equipment_optimization_ui.cjs").applyEquipmentOptimizationUi(b);
require('./lib/engraving_refine_cost.cjs').applyEngravingRefineCost(b);
b.write(UI_PATH, {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Engraving/MagicEngravingUILogic.mlua",
    props: props,
  },
});

console.log(JSON.stringify({ output: UI_PATH, entities: b.listEntities().length }));
