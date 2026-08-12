"use strict";

const fs = require("fs");
const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");
const { applySimpleFantasyTheme } = require("./lib/apply_simplefantasy_theme.cjs");
const registry = require("./canonical_ui_registry.json");

const ROOT = path.resolve(__dirname, "../../..");
const UI_DIR = path.join(ROOT, "ui");

function requireCanonicalTemplate(builder, templatePath, legacyPaths) {
  if (!builder.find(templatePath)) throw new Error(`Missing canonical recycle template: ${templatePath}`);
  for (const legacyPath of legacyPaths) {
    if (builder.find(legacyPath)) throw new Error(`Legacy static recycle cell returned: ${legacyPath}`);
  }
}

function configureRecycler(builder, viewportPath, templateName, crossAxisCount) {
  if (builder.getComponent(viewportPath, "MOD.Core.ScrollLayoutGroupComponent")) {
    builder.removeComponent(viewportPath, "MOD.Core.ScrollLayoutGroupComponent");
  }
  builder.upsertComponent(viewportPath, "script.RecycleScrollView", {
    ScrollingType: 1,
    CrossAxisItemCount: crossAxisCount,
    ChildAlignmentType: crossAxisCount > 1 ? 1 : 0,
    ScrollSensitivity: 1,
  });
  const templatePath = `${viewportPath}/${templateName}`;
  const sprite = builder.getComponent(templatePath, "MOD.Core.SpriteGUIRendererComponent");
  if (sprite) sprite.ImageRUID = { DataId: R.characterSlot };
}

const INERT_PRODUCTION_LEAVES = Object.freeze({
  CharacterDetailUI: [
    "ScreenRoot/Window/Center/WoodSeparator",
    "ScreenRoot/Window/Left/WoodSeparator",
    "ScreenRoot/Window/Right/WoodSeparator",
  ],
  FacilityManagementUI: [
    "ScreenRoot/Window/FacilityPanel/WoodSeparator",
    "ScreenRoot/Window/JobPanel/WoodSeparator",
  ],
  SeasonPassUI: [
    "ScreenRoot/Window/LeftPanel/WoodSeparator",
    "ScreenRoot/Window/RightPanel/WoodSeparator",
  ],
  SkillChoiceUI: ["ScreenRoot/Window/Body/WoodSeparator"],
  TransferMarketUI: ["ScreenRoot/Window/DetailPanel/WoodSeparator"],
});

const REQUIRED_TOUCH_TARGETS = Object.freeze({
  ShopUI: [
    "ScreenRoot/Window/BottomBar/Pagination/Prev",
    "ScreenRoot/Window/BottomBar/Pagination/Next",
    "ScreenRoot/Window/BottomBar/Pagination/Item",
    "ScreenRoot/Window/BottomBar/Pagination/Item/Default",
    "ScreenRoot/Window/BottomBar/Pagination/Item/Selected",
  ],
  ExpeditionDispatchUI: [
    "ScreenRoot/Window/Content/MembersStep/ConfirmMembersButton",
    "ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/EquipmentChangeButton",
  ],
  HeadquartersUI: [
    "ScreenRoot/Window/SettingsButton",
    "ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/Btn_Prev",
    "ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/Btn_Next",
  ],
});

function patchFixedSize(builder, absolutePath, width, height) {
  if (!builder.find(absolutePath)) return;
  builder.patchComponent(absolutePath, "MOD.Core.UITransformComponent", {
    RectSize: { x: width, y: height },
  });
}

function patchCenteredFixedSize(builder, absolutePath, width, height) {
  if (!builder.find(absolutePath)) return;
  builder.patchComponent(absolutePath, "MOD.Core.UITransformComponent", {
    AlignmentOption: 0,
    AnchorsMin: { x: 0.5, y: 0.5 }, AnchorsMax: { x: 0.5, y: 0.5 },
    Pivot: { x: 0.5, y: 0.5 }, RectSize: { x: width, y: height },
    anchoredPosition: { x: 0, y: 0 },
  });
}

function normalizeProductionUiQuality() {
  for (const fileName of registry.productionUi || []) {
    const name = path.basename(fileName, ".ui");
    const file = path.join(UI_DIR, fileName);
    const builder = UIBuilder.read(file);
    for (const relativePath of INERT_PRODUCTION_LEAVES[name] || []) {
      const absolutePath = `/ui/${name}/${relativePath}`;
      if (builder.find(absolutePath)) builder.remove(absolutePath);
    }

    for (const entity of builder.listEntities()) {
      const text = builder.getComponent(entity.path, "MOD.Core.TextGUIRendererComponent");
      if (text && text.Text !== "" && text.FontSize < 24
          && !/(Badge|TypeText|Node|Edge|Arrow|Debug|Counter)/.test(entity.path)) {
        text.FontSize = 24;
        if (text.MinSize != null && text.MinSize < 24) text.MinSize = 24;
      }
      if (entity.name === "Title" && /\/ScreenRoot\/Window\/Title$/.test(entity.path)) {
        builder.patch(entity.path, { display_order: 900 });
      }
      if (entity.name === "CloseButton") {
        patchFixedSize(builder, entity.path, 88, 88);
        builder.patch(entity.path, { display_order: 1000 });
        const iconPath = `${entity.path}/Icon`;
        if (builder.find(iconPath)) {
          patchFixedSize(builder, iconPath, 48, 48);
          builder.patch(iconPath, { display_order: 1001 });
        }
      }
    }

    for (const relativePath of REQUIRED_TOUCH_TARGETS[name] || []) {
      patchFixedSize(builder, `/ui/${name}/${relativePath}`, 88, 88);
    }

    if (name === "ShopUI") {
      const pagination = "/ui/ShopUI/ScreenRoot/Window/BottomBar/Pagination";
      patchFixedSize(builder, pagination, 680, 96);
      patchFixedSize(builder, `${pagination}/ScrollLayout`, 472, 88);
      patchCenteredFixedSize(builder, `${pagination}/Item`, 88, 88);
      patchCenteredFixedSize(builder, `${pagination}/Item/Default`, 88, 88);
      patchCenteredFixedSize(builder, `${pagination}/Item/Selected`, 88, 88);
      const layout = builder.getComponent(`${pagination}/ScrollLayout`, "MOD.Core.ScrollLayoutGroupComponent");
      if (layout) layout.CellSize = { x: 88, y: 88 };
    }

    for (const entity of builder.listEntities()) {
      const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      if (!sprite || sprite.Color == null) continue;
      if (entity.name === "CloseButton") {
        sprite.Color.a = 0;
      } else if (entity.kind === "BTN"
          || /\/(Star[1-5]|Img_Icon|Img_Outline|Item|Img_Rotation)$/.test(entity.path)) {
        sprite.Color.a = 1;
      }
    }

    builder.write(file, { lint: true, strict: true, lint_verbose: false });
  }
}

function refactorDispatch() {
  const file = path.join(UI_DIR, "ExpeditionDispatchUI.ui");
  const builder = UIBuilder.read(file);
  const viewport = "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/MemberScroll";
  requireCanonicalTemplate(builder, `${viewport}/ItemTemplate`,
    Array.from({ length: 30 }, (_, index) => `${viewport}/MemberButton${String(index + 1).padStart(2, "0")}`));
  configureRecycler(builder, viewport, "ItemTemplate", 4);
  applySimpleFantasyTheme(builder, "ExpeditionDispatchUI");
  builder.write(file, { lint: true, strict: true, lint_verbose: true });
}

function refactorMaintenance() {
  const file = path.join(UI_DIR, "ExpeditionMaintenanceUI.ui");
  const builder = UIBuilder.read(file);
  const viewport = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterRail/RosterScroll";
  requireCanonicalTemplate(builder, `${viewport}/ItemTemplate`,
    Array.from({ length: 30 }, (_, index) => `${viewport}/RosterButton${String(index + 1).padStart(2, "0")}`));
  configureRecycler(builder, viewport, "ItemTemplate", 1);
  // Remove inert legacy layout leaves retained by the pre-package builder. They have
  // no bindings or children; two separators also carried visible empty RUID warnings.
  for (const leaf of [
    "CharacterTab/Content",
    "CharacterTab/DetailPanel/WoodSeparator",
    "EquipmentTab/Content",
    "EquipmentTab/CurrentPanel/WoodSeparator",
    "GrowthItemsTab/Content",
    "GrowthItemsTab/Title",
    "GrowthTab/Content",
    "SpecialTab/Content",
  ]) {
    const target = `/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/${leaf}`;
    if (builder.find(target)) builder.remove(target);
  }
  applySimpleFantasyTheme(builder, "ExpeditionMaintenanceUI");
  builder.write(file, { lint: true, strict: true, lint_verbose: true });
}

function refactorHeadquartersControls() {
  const file = path.join(UI_DIR, "HeadquartersUI.ui");
  const builder = UIBuilder.read(file);
  const settings = "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/SETTINGS";
  if (!builder.find(settings)) {
    builder.empty("ScreenRoot/Window/ContentRoot/SETTINGS", {
      anchor: "stretch", enable: false, display_order: 40,
    });
    builder.text("ScreenRoot/Window/ContentRoot/SETTINGS/Body", "", {
      anchor: "top-center", pos: [0, -50], rect_size: [760, 80], font_size: 28,
      color: "#FFF4D8", display_order: 1,
    });
    builder.button("ScreenRoot/Window/ContentRoot/SETTINGS/BackButton", "BACK", {
      anchor: "bottom-center", pos: [0, 38], rect_size: [260, 88],
      image_ruid: R.back, display_order: 25,
    });
  }
  const settingsButton = "/ui/HeadquartersUI/ScreenRoot/Window/SettingsButton";
  if (!builder.find(settingsButton)) {
    builder.button("ScreenRoot/Window/SettingsButton", "SETTINGS", {
      anchor: "top-right", pos: [-270, -46], rect_size: [210, 88],
      image_ruid: R.secondary, display_order: 950,
    });
  }
  const legacyButton = `${settings}/LanguageDropdownButton`;
  const legacyPanel = `${settings}/LanguageDropdownPanel`;
  if (builder.find(legacyButton)) builder.remove(legacyButton);
  if (builder.find(legacyPanel)) builder.remove(legacyPanel);
  const root = `${settings}/LanguageDropdown`;
  if (!builder.find(root)) {
    builder.empty("ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown", {
      anchor: "center", pos: [0, 85], rect_size: [456, 88], display_order: 30,
    });
    builder.button("ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown/Btn", "", {
      anchor: "stretch", image_ruid: R.dropdown, display_order: 1,
    });
    builder.sprite("ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown/Btn/Img_Icon", {
      anchor: "right-center", pos: [-34, 0], rect_size: [28, 28], image_ruid: R.arrow,
      raycast: false, display_order: 2,
    });
    builder.panel("ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown/Img_Outline", {
      anchor: "top-center", pos: [0, -174], rect_size: [472, 260], image_ruid: R.panel,
      raycast: false, enable: false, display_order: 2,
    });
    builder.gridView("ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown/GridView", {
      anchor: "top-center", pos: [0, -174], rect_size: [456, 252], color: "#FFF7E8",
      alpha: 1, raycast: true, display_order: 3, total_count: 0,
      cell_size: { x: 440, y: 52 }, fixed_count: 1, fixed_type: 0,
      spacing: { x: 0, y: 4 }, padding: [8, 8, 8, 8], use_scroll: true,
      scroll_bar_visible: 1, scroll_bar_thickness: 8, enable: false,
    });
    builder.button("ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown/Item", "", {
      anchor: "center", rect_size: [440, 52], image_ruid: R.secondary,
      enable: false, display_order: 4,
    });
  }
  builder.upsertComponent(root, "script.UIDropdown", {
    PlaceHolder: "Language",
    DropdownDirection: 0,
    IsShowAll: true,
    UseAnimation: false,
  });
  builder.upsertComponent(`${root}/Item`, "script.UIDropdownItem", {});
  const btnTransform = builder.getComponent(`${root}/Btn`, "MOD.Core.UITransformComponent");
  if (btnTransform) btnTransform.RectSize = { x: 456, y: 88 };

  const selector = `${settings}/StatLabelSelector`;
  if (!builder.find(selector)) {
    builder.empty("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector", {
      anchor: "center", pos: [0, -15], rect_size: [456, 88], display_order: 20,
    });
    builder.text("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/Text", "KO", {
      anchor: "center", rect_size: [250, 52], font_size: 26, color: "#26324A", display_order: 1,
    });
    builder.button("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/Btn_Prev", "<", {
      anchor: "left-center", pos: [44, 0], rect_size: [88, 88], image_ruid: R.back, display_order: 2,
    });
    builder.button("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/Btn_Next", ">", {
      anchor: "right-center", pos: [-44, 0], rect_size: [88, 88], image_ruid: R.arrowRight, display_order: 3,
    });
    builder.scrollLayout("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/ScrollLayout", {
      anchor: "bottom-center", pos: [0, 0], rect_size: [100, 12], layout_type: 0,
      spacing: 8, cell_size: [12, 12], use_scroll: false, enable: false, display_order: 4,
    });
    builder.sprite("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector/Item", {
      anchor: "center", rect_size: [12, 12], image_ruid: R.select, enable: false, display_order: 5,
    });
  }
  builder.upsertComponent(selector, "script.UIHorizontalSelector", {
    IsLoop: true, UseIndicator: false, UseAnimation: false,
  });

  const volume = `${settings}/VolumeSlider`;
  if (!builder.find(volume)) {
    builder.empty("ScreenRoot/Window/ContentRoot/SETTINGS/VolumeSlider", {
      anchor: "center", pos: [0, -90], rect_size: [456, 64], display_order: 21,
    });
    builder.slider("ScreenRoot/Window/ContentRoot/SETTINGS/VolumeSlider/Slider", {
      anchor: "left-center", pos: [180, 0], rect_size: [340, 30], image_ruid: R.progressBack,
      min_val: 0, max_val: 1, value: 1, use_handle: true, display_order: 1,
    });
    builder.text("ScreenRoot/Window/ContentRoot/SETTINGS/VolumeSlider/Text", "100%", {
      anchor: "right-center", pos: [-50, 0], rect_size: [90, 48], font_size: 22,
      color: "#26324A", display_order: 2,
    });
  }
  builder.upsertComponent(volume, "script.UISlider", {
    UseMultiplier: true, Multiplier: 100, RenderPrecision: 0, RenderPostfixStr: "%",
  });

  const toggle = `${settings}/VerboseToggle`;
  if (!builder.find(toggle)) {
    builder.button("ScreenRoot/Window/ContentRoot/SETTINGS/VerboseToggle", "", {
      anchor: "center", pos: [0, -165], rect_size: [300, 64], image_ruid: R.secondary, display_order: 22,
    });
    builder.text("ScreenRoot/Window/ContentRoot/SETTINGS/VerboseToggle/OnState", "LOG ON", {
      anchor: "stretch", rect_size: [300, 64], font_size: 22, color: "#66D39A", enable: false, display_order: 1,
    });
    builder.text("ScreenRoot/Window/ContentRoot/SETTINGS/VerboseToggle/OffState", "LOG OFF", {
      anchor: "stretch", rect_size: [300, 64], font_size: 22, color: "#8E96A8", display_order: 2,
    });
  }
  builder.upsertComponent(toggle, "script.UICompoundButton", { IsOn: false, UseAnimation: false });

  const spinner = "/ui/HeadquartersUI/ScreenRoot/Window/LoadingSpinner";
  if (!builder.find(spinner)) {
    builder.empty("ScreenRoot/Window/LoadingSpinner", {
      anchor: "bottom-right", pos: [-70, 70], rect_size: [48, 48], enable: false, display_order: 999,
    });
    builder.sprite("ScreenRoot/Window/LoadingSpinner/Img_Rotation", {
      anchor: "stretch", rect_size: [48, 48], image_ruid: R.arrow, raycast: false, display_order: 1,
    });
  }
  builder.upsertComponent(spinner, "script.UILoadingSpinner", { RotationAngle: 30, Interval: 0.08 });
  applySimpleFantasyTheme(builder, "HeadquartersUI");
  builder.patchComponent(`${settings}/Body`, "MOD.Core.TextGUIRendererComponent", {
    FontColor: { r: 0.20, g: 0.15, b: 0.10, a: 1 },
  });
  builder.patchComponent(`${settings}/BackButton`, "MOD.Core.SpriteGUIRendererComponent", {
    ImageRUID: { DataId: R.secondary }, Color: { r: 1, g: 1, b: 1, a: 1 },
  });
  builder.patchComponent(`${settings}/BackButton`, "MOD.Core.TextGUIRendererComponent", {
    FontColor: { r: 1, g: 0.95, b: 0.84, a: 1 },
  });
  builder.write(file, {
    lint: true,
    strict: true,
    lint_verbose: true,
    bind: {
      mlua: "RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua",
      props: {
        SettingsButton: "ScreenRoot/Window/SettingsButton",
        SettingsBodyText: "ScreenRoot/Window/ContentRoot/SETTINGS/Body",
        SettingsBackButton: "ScreenRoot/Window/ContentRoot/SETTINGS/BackButton",
        LanguageDropdownEntity: "ScreenRoot/Window/ContentRoot/SETTINGS/LanguageDropdown",
        StatLabelSelectorEntity: "ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelSelector",
        VolumeSliderEntity: "ScreenRoot/Window/ContentRoot/SETTINGS/VolumeSlider",
        VerboseToggleEntity: "ScreenRoot/Window/ContentRoot/SETTINGS/VerboseToggle",
        LoadingSpinnerEntity: "ScreenRoot/Window/LoadingSpinner",
      },
    },
  });
}

function refactorShopPagination() {
  const file = path.join(UI_DIR, "ShopUI.ui");
  const builder = UIBuilder.read(file);
  const bottom = "/ui/ShopUI/ScreenRoot/Window/BottomBar";
  for (const name of ["PreviousPageButton", "PageText", "NextPageButton"]) {
    const target = `${bottom}/${name}`;
    if (builder.find(target)) builder.remove(target);
  }
  const root = `${bottom}/Pagination`;
  if (!builder.find(root)) {
    builder.empty("ScreenRoot/Window/BottomBar/Pagination", {
      anchor: "center", pos: [-430, 24], rect_size: [680, 96], display_order: 10,
    });
    builder.button("ScreenRoot/Window/BottomBar/Pagination/Prev", "‹", {
      anchor: "left-center", pos: [44, 0], rect_size: [88, 88], image_ruid: R.back,
      display_order: 1,
    });
    builder.button("ScreenRoot/Window/BottomBar/Pagination/Next", "›", {
      anchor: "right-center", pos: [-44, 0], rect_size: [88, 88], image_ruid: R.arrowRight,
      display_order: 2,
    });
    builder.scrollLayout("ScreenRoot/Window/BottomBar/Pagination/ScrollLayout", {
      anchor: "center", pos: [0, 0], rect_size: [472, 88], layout_type: 0,
      spacing: 8, cell_size: [88, 88], use_scroll: false, display_order: 3,
    });
    builder.empty("ScreenRoot/Window/BottomBar/Pagination/Item", {
      anchor: "center", rect_size: [88, 88], enable: false, display_order: 4,
    });
    builder.button("ScreenRoot/Window/BottomBar/Pagination/Item/Default", "", {
      anchor: "stretch", image_ruid: R.secondary, display_order: 1,
    });
    builder.button("ScreenRoot/Window/BottomBar/Pagination/Item/Selected", "", {
      anchor: "stretch", image_ruid: R.tabSelected, enable: false, display_order: 2,
    });
  }
  builder.upsertComponent(root, "script.UICenteredPagination", {
    UseEllipsis: true,
    TotalPagesToShow: 5,
    OuterPagesToShow: 1,
  });
  builder.upsertComponent(`${root}/Item`, "script.UIPaginationItem", {});
  applySimpleFantasyTheme(builder, "ShopUI");
  builder.write(file, {
    lint: true,
    strict: true,
    lint_verbose: true,
    bind: {
      mlua: "RootDesk/MyDesk/Season/UI/ShopUILogic.mlua",
      props: { PaginationEntity: "ScreenRoot/Window/BottomBar/Pagination" },
    },
  });
}

function refactorMailboxList() {
  const file = path.join(UI_DIR, "MailboxUI.ui");
  const builder = UIBuilder.read(file);
  const viewport = "/ui/MailboxUI/ScreenRoot/Window/ListPanel";
  const template = `${viewport}/ItemTemplate`;
  requireCanonicalTemplate(builder, template,
    Array.from({ length: 8 }, (_, index) => `${viewport}/MailButton${index + 1}`));
  builder.patchComponent(template, "MOD.Core.UITransformComponent", {
    AlignmentOption: 0,
    AnchorsMin: { x: 0.5, y: 0.5 }, AnchorsMax: { x: 0.5, y: 0.5 },
    Pivot: { x: 0.5, y: 0.5 }, RectSize: { x: 610, y: 88 },
    anchoredPosition: { x: 0, y: 0 },
  });
  configureRecycler(builder, viewport, "ItemTemplate", 1);
  for (const separator of [`${viewport}/WoodSeparator`,
    "/ui/MailboxUI/ScreenRoot/Window/DetailPanel/WoodSeparator"]) {
    if (builder.find(separator)) builder.remove(separator);
  }
  applySimpleFantasyTheme(builder, "MailboxUI");
  builder.write(file, {
    lint: true,
    strict: true,
    lint_verbose: true,
    bind: {
      mlua: "RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua",
      props: { MailRecyclerEntity: "ScreenRoot/Window/ListPanel" },
    },
  });
}

function refactorRewardSummaryList() {
  const file = path.join(UI_DIR, "RewardSummaryUI.ui");
  const builder = UIBuilder.read(file);
  const viewport = "/ui/RewardSummaryUI/ScreenRoot/Window/ScrollViewport/Content";
  const legacyTemplate = `${viewport}/RowTemplate`;
  const template = `${viewport}/ItemTemplate`;
  requireCanonicalTemplate(builder, template, [legacyTemplate]);
  configureRecycler(builder, viewport, "ItemTemplate", 1);
  applySimpleFantasyTheme(builder, "RewardSummaryUI");
  builder.write(file, {
    lint: true,
    strict: true,
    lint_verbose: true,
    bind: {
      mlua: "RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua",
      props: { RewardRecyclerEntity: "ScreenRoot/Window/ScrollViewport/Content" },
    },
  });
}

function refactorPartyHudProgressBars() {
  const file = path.join(UI_DIR, "PartyStatusHudUI.ui");
  const builder = UIBuilder.read(file);
  for (const side of ["PlayerPartyRoot", "RivalPartyRoot"]) {
    for (let index = 1; index <= 3; index += 1) {
      const bar = `/ui/PartyStatusHudUI/ScreenRoot/${side}/Member${index}/HPBar`;
      const fill = `${bar}/Fill`;
      builder.upsertComponent(bar, "script.UIFilledProgressBar", {
        Value: 10000, MaxValue: 10000, RenderTextType: 0, UseAnimation: false,
      });
      const sprite = builder.getComponent(fill, "MOD.Core.SpriteGUIRendererComponent");
      if (sprite) {
        sprite.ImageRUID = { DataId: R.progressHP };
        sprite.Type = 3;
        sprite.FillMethod = 0;
        sprite.FillAmount = 1;
      }
    }
  }
  applySimpleFantasyTheme(builder, "PartyStatusHudUI");
  builder.write(file, { lint: true, strict: true, lint_verbose: true });
}

function themeRemainingUi() {
  const production = new Set(registry.productionUi || []);
  const referenceOnly = new Set(registry.referenceOnlyUi || []);
  for (const name of [...production].sort()) {
    if (referenceOnly.has(name)) throw new Error(`UI cannot be both production and reference-only: ${name}`);
    if (name === "ExpeditionDispatchUI.ui" || name === "ExpeditionMaintenanceUI.ui"
      || name === "HeadquartersUI.ui" || name === "ShopUI.ui" || name === "MailboxUI.ui"
      || name === "PartyStatusHudUI.ui") continue;
    const file = path.join(UI_DIR, name);
    if (!fs.existsSync(file)) throw new Error(`Production UI missing: ${name}`);
    const builder = UIBuilder.read(file);
    const screenName = path.basename(name, ".ui");
    const stats = applySimpleFantasyTheme(builder, screenName);
    builder.write(file, { lint: true, strict: true, lint_verbose: false });
    console.log(`THEME ${name} samples=${stats.samples.join("+") || "core-only"} sprites=${stats.spriteCount} buttons=${stats.buttonCount}`);
  }
}

refactorDispatch();
refactorMaintenance();
refactorHeadquartersControls();
refactorShopPagination();
refactorMailboxList();
refactorRewardSummaryList();
refactorPartyHudProgressBars();
themeRemainingUi();
normalizeProductionUiQuality();
