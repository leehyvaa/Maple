const fs = require("fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");

const UI_PATH = "ui/MailboxUI.ui";
const b = fs.existsSync(UI_PATH) ? UIBuilder.read(UI_PATH) : new UIBuilder("MailboxUI");

function text(path, key, options = {}) {
  b.text(path, key, { ...options, is_localization_key: String(key).startsWith("ui.") });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", BestFit: options.best_fit ?? false,
    MinSize: options.min_size ?? Math.min(options.size ?? 24, 24),
    MaxSize: options.max_size ?? options.size ?? 24, Overflow: options.overflow ?? 2,
  });
}

function button(path, key, options = {}) {
  b.button(path, key, {
    rect_size: [300, 88], font_size: 26, image_ruid: R.button,
    bg_color: "#FFFFFF", alpha: 1,
    color: options.color ?? ((options.image_ruid ?? R.button) === R.ok ? "#653122" : "#FFF1C8"),
    ...options, is_localization_key: String(key).startsWith("ui."),
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true,
    MinSize: options.min_size ?? 22, MaxSize: options.font_size ?? 26,
    Overflow: 2, Padding: { left: 14, right: 14, top: 8, bottom: 8 },
  });
}

function closeButton(path) {
  button(path, "", { anchor: "top-right", pos: [-58, -54], rect_size: [88, 88], image_ruid: R.close, alpha: 0 });
  b.sprite(`${path}/Icon`, { rect_size: [48, 48], image_ruid: R.close, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patch(path, { display_order: 1000 });
  b.patch(`${path}/Icon`, { display_order: 1001 });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#17120D", alpha: 0.84, raycast: true });
b.empty("ScreenRoot/SafeArea", { anchor: "stretch" });
b.patch("ScreenRoot/SafeArea", { offset_min: [48, 32], offset_max: [-48, -32] });
b.sprite("ScreenRoot/SafeArea/Window", { pos: [0, -35], rect_size: [1440, 780], image_ruid: R.panel, color: "#FFFFFF", raycast: true });
text("ScreenRoot/SafeArea/Window/Title", "ui.p2.mail.title", { anchor: "top-center", pos: [-400, -54], rect_size: [520, 66], size: 44, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
closeButton("ScreenRoot/SafeArea/Window/CloseButton");

b.panel("ScreenRoot/SafeArea/Window/ListPanel", { pos: [-350, -10], rect_size: [640, 590], color: "#FFF3D6", alpha: 1, raycast: true });
text("ScreenRoot/SafeArea/Window/ListPanel/Header", "ui.p2.mail.received", { anchor: "top-center", pos: [0, -30], rect_size: [560, 48], size: 30, bold: true, color: "#55351B" });
button("ScreenRoot/SafeArea/Window/ListPanel/ItemTemplate", "ui.p2.mail.item", { rect_size: [540, 88], font_size: 24, min_size: 20 });
b.upsertComponent("/ui/MailboxUI/ScreenRoot/SafeArea/Window/ListPanel", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });

button("ScreenRoot/SafeArea/Window/GeneralTab", "ui.p2.mail.general", { anchor: "top-left", pos: [220, -126], rect_size: [230, 88] });
button("ScreenRoot/SafeArea/Window/MarketTab", "ui.p2.mail.market", { anchor: "top-left", pos: [465, -126], rect_size: [230, 88] });

b.panel("ScreenRoot/SafeArea/Window/DetailPanel", { pos: [330, -10], rect_size: [650, 590], color: "#FFF3D6", alpha: 1, raycast: true });
text("ScreenRoot/SafeArea/Window/DetailPanel/Header", "ui.p2.mail.detail", { anchor: "top-center", pos: [0, -30], rect_size: [580, 48], size: 30, bold: true, color: "#55351B" });
text("ScreenRoot/SafeArea/Window/DetailPanel/MetaText", "", { anchor: "top-center", pos: [0, -88], rect_size: [560, 60], size: 21, color: "#8A5B22", alignment: 0, best_fit: true, min_size: 18 });
text("ScreenRoot/SafeArea/Window/DetailPanel/DetailText", "ui.p2.mail.select", { anchor: "top-center", pos: [0, -150], rect_size: [560, 140], size: 25, color: "#4B3A28", alignment: 0, best_fit: true, min_size: 21 });
b.gridView("ScreenRoot/SafeArea/Window/DetailPanel/AttachmentGrid", { pos: [0, -85], rect_size: [560, 100], color: "#F6E2B8", alpha: 0.72, raycast: true, total_count: 0, cell_size: { x: 170, y: 88 }, fixed_count: 3, fixed_type: 0, spacing: { x: 12, y: 0 }, padding: [0, 0, 0, 0], use_scroll: false });
button("ScreenRoot/SafeArea/Window/DetailPanel/AttachmentItemTemplate", "ui.p2.mail.attachment", { pos: [0, -85], rect_size: [170, 88], font_size: 24, min_size: 20, enable: false });
button("ScreenRoot/SafeArea/Window/DetailPanel/ReadButton", "ui.p2.mail.read", { anchor: "bottom-center", pos: [-150, 40], rect_size: [260, 88], image_ruid: R.ok });
button("ScreenRoot/SafeArea/Window/DetailPanel/ClaimButton", "ui.p2.mail.claim", { anchor: "bottom-center", pos: [150, 40], rect_size: [260, 88], image_ruid: R.ok });

button("ScreenRoot/SafeArea/Window/RefreshButton", "ui.p2.common.refresh", { anchor: "top-right", pivot: [1, 1], pos: [-235, -25], rect_size: [200, 88] });
button("ScreenRoot/SafeArea/Window/ClaimAllButton", "ui.p2.mail.claim_all", { anchor: "top-right", pivot: [1, 1], pos: [-450, -25], rect_size: [200, 88], image_ruid: R.ok });
text("ScreenRoot/SafeArea/Window/StatusText", "ui.p2.mail.loading", { anchor: "bottom-center", pos: [0, 14], rect_size: [980, 44], size: 24, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });

const props = {
  ScreenRoot: "ScreenRoot",
  CloseButton: "ScreenRoot/SafeArea/Window/CloseButton",
  GeneralTab: "ScreenRoot/SafeArea/Window/GeneralTab",
  MarketTab: "ScreenRoot/SafeArea/Window/MarketTab",
  RefreshButton: "ScreenRoot/SafeArea/Window/RefreshButton",
  ClaimAllButton: "ScreenRoot/SafeArea/Window/ClaimAllButton",
  MailRecyclerEntity: "ScreenRoot/SafeArea/Window/ListPanel",
  ReadButton: "ScreenRoot/SafeArea/Window/DetailPanel/ReadButton",
  ClaimButton: "ScreenRoot/SafeArea/Window/DetailPanel/ClaimButton",
  MetaText: "ScreenRoot/SafeArea/Window/DetailPanel/MetaText",
  DetailText: "ScreenRoot/SafeArea/Window/DetailPanel/DetailText",
  AttachmentGrid: "ScreenRoot/SafeArea/Window/DetailPanel/AttachmentGrid",
  AttachmentItemTemplate: "ScreenRoot/SafeArea/Window/DetailPanel/AttachmentItemTemplate",
  StatusText: "ScreenRoot/SafeArea/Window/StatusText",
};

b.write(UI_PATH, { lint: true, strict: true, lint_verbose: true, bind: { mlua: "RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua", props } });
console.log(JSON.stringify({ output: UI_PATH, entities: b.listEntities().length }));
