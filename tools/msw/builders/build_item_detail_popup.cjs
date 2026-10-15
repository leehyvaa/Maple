"use strict";
// Shared item detail popup (2026-10-13). Every screen that lets the player tap an item icon opens this one
// popup through ItemDetailPopupLogic:Open(row); no screen authors its own detail card.
//   ItemDetailPopupUI/ScreenRoot              hidden until a popup opens
//   ItemDetailPopupUI/ScreenRoot/Dim          full-screen dim; a tap anywhere closes the popup
//   ItemDetailPopupUI/ScreenRoot/Dim/Card     the shared info card (Icon / Title / Grade / Level / Description), the
//                                             same shape and skin as every item and skill tooltip; the logic centres it
// Its own UI group: PopupGroup belongs to NoticePopupLogic, which enables and disables that whole group.
// At open the logic moves this group to the top and UIPresentationOverlayOrderLogic keeps notices and toasts above it.
// Idempotent: re-runs upsert the tree so entity UUIDs stay stable. Usage: node tools/msw/builders/build_item_detail_popup.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { authorInfoTooltip } = require("./lib/monster_info_tooltip_layout.cjs");

const FILE = path.join(root, "ui", "ItemDetailPopupUI" + ".ui");
// Group order 47: just under PopupGroup (48), as every screen group must be (audit_ui_qa OVERLAY_ORDER).
const ORDER = 47;
const b = fs.existsSync(FILE) ? UIBuilder.read(FILE) : new UIBuilder("ItemDetailPopupUI", ORDER, true);
b.patch("/ui/ItemDetailPopupUI", { display_order: ORDER });
b.patchComponent("/ui/ItemDetailPopupUI", "MOD.Core.UIGroupComponent", { GroupOrder: ORDER, DefaultShow: true });

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent", GroupAlpha: 1, Interactable: true, BlocksRaycasts: true, Enable: true,
});
b.button("ScreenRoot/Dim", "", { anchor: "middle-center", pos: [0, 0], rect_size: [7680, 4320], font_size: 20,
  bg_color: { r: 0, g: 0, b: 0, a: 0.55 } });
b.patchComponent("ScreenRoot/Dim", "MOD.Core.ButtonComponent", { Transition: 0 });
authorInfoTooltip(b, "ScreenRoot/Dim/Card");
// The card is a passive layer: taps on it reach the dim and close the popup like any tap outside it.
b.patch("ScreenRoot/Dim/Card", { enable: true });
b.write(FILE);
console.log("item detail popup ready:", b.listEntities().map((e) => e.name).join(","));
