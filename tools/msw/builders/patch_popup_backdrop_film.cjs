// Small confirm popups dim the screen with four exterior DismissOutside strips that stop exactly at the
// popup rectangle. The panel skin (panel-window) has rounded corners and a ~5 px transparent rim, so the
// strips left light corners and edges around the window: it read as an odd highlight frame (2026-10-09).
// This pass moves the visible film behind the panel: a full-screen Backdrop child, then a PanelFrame
// child carrying the owner's skin. The owner's own sprite and the strips stay as transparent raycast
// surfaces, so outside-tap dismissal (UIScreenDismissLogic) and click blocking are unchanged.
// Reapply-safe: existing Backdrop / PanelFrame children are reused.
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require(path.join(root, "tools/msw/builders/lib/project_ui_builder.cjs"));
const { DIM_RUID, STRIP_FILM } = require("./lib/ui_modal_film_policy.cjs");
const T = "MOD.Core.UITransformComponent", S = "MOD.Core.SpriteGUIRendererComponent";

const TARGETS = {
  ExpeditionMaintenanceUI: [
    "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup",
    "ScreenRoot/Window/CharacterTab/ReleaseConfirm",
    "ScreenRoot/Window/EquipmentTab/ConfirmPopup",
  ],
};
const SIDES = ["Left", "Right", "Top", "Bottom"];
// Window sizes and inner layout are owned by patch_maintenance_confirm_layouts.cjs; run that first, and this
// pass sizes the frame and the dismiss strips from the owner's current rect.
const RESIZE = {};

function applyBackdrop(b, owner) {
  const ownerSprite = b.getComponent(owner, S);
  if (!ownerSprite) throw Error("Missing owner sprite " + owner);
  const resize = RESIZE[owner];
  if (resize) {
    b.patch(owner, { rect_size: resize.size });
    for (const [child, geometry] of Object.entries(resize.children)) b.patch(owner + "/" + child, geometry);
  }
  const t = b.getComponent(owner, T), w = t.RectSize.x, h = t.RectSize.y, pv = t.Pivot || { x: 0.5, y: 0.5 };
  const cx = (0.5 - pv.x) * w, cy = (0.5 - pv.y) * h;
  const prefix = b.find(owner).path + "/";
  const frame = owner + "/PanelFrame", backdrop = owner + "/Backdrop";
  // The skin moves to PanelFrame once; a reapply keeps the frame's copy instead of the now transparent owner.
  const skin = b.find(frame) ? b.getComponent(frame, S) : structuredClone(ownerSprite);
  // Existing children shift up two slots so the backdrop and frame draw first.
  const fresh = !b.find(backdrop);
  if (fresh) {
    for (const e of b.listEntities().filter(e => e.path.startsWith(prefix) && !e.path.slice(prefix.length).includes("/"))) {
      b.patch(e.path, { display_order: (b.find(e.path).jsonString.displayOrder || 0) + 2 });
    }
  }
  if (!b.find(backdrop)) b.sprite(backdrop, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [cx, cy], rect_size: [8000, 8000], raycast: false });
  b.patch(backdrop, { display_order: 0, pos: [cx, cy], rect_size: [8000, 8000] });
  b.patchComponent(backdrop, S, { ImageRUID: { DataId: DIM_RUID }, Type: 1, FillCenter: true, Color: { ...STRIP_FILM }, RaycastTarget: false });
  if (!b.find(frame)) b.sprite(frame, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [cx, cy], rect_size: [w, h], raycast: false });
  b.patch(frame, { display_order: 1, pos: [cx, cy], rect_size: [w, h] });
  b.patchComponent(frame, S, { ...skin, RaycastTarget: false });
  // The owner keeps its raycast surface (click blocking inside the window) but no longer draws.
  b.patchComponent(owner, S, { Color: { ...ownerSprite.Color, a: 0 } });
  // Outside-tap strips follow the window size (same geometry as patch_ui_dismiss_policy.cjs).
  const strips = { Left: [cx - w / 2 - 2000, cy, 4000, 8000], Right: [cx + w / 2 + 2000, cy, 4000, 8000],
    Top: [cx, cy + h / 2 + 2000, w, 4000], Bottom: [cx, cy - h / 2 - 2000, w, 4000] };
  for (const side of SIDES) {
    const strip = owner + "/DismissOutside" + side;
    if (!b.find(strip)) throw Error("Missing strip " + strip);
    const [x, y, sw, sh] = strips[side];
    b.patch(strip, { pos: [x, y], rect_size: [sw, sh] });
    b.patchComponent(strip, S, { Color: { ...STRIP_FILM, a: 0 } });
  }
  return { owner, size: [w, h], fresh };
}

for (const [name, owners] of Object.entries(TARGETS)) {
  const file = path.join(root, "ui", name + "." + "ui");
  const b = UIBuilder.read(file);
  for (const owner of owners) console.log(JSON.stringify({ ui: name, ...applyBackdrop(b, owner) }));
  b.write(file);
}
