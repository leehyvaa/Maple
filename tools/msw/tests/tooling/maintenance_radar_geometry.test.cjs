"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyMaintenanceRadarGeometry, RADAR, LEGACY } = require("../../builders/patch_maintenance_radar_geometry.cjs");
const { applyMaintenanceGalleryProfile } = require("../../builders/patch_maintenance_gallery_profile.cjs");
test("maintenance radar reuses native geometry and removes only duplicate scan sprites", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const prefix = b.find(RADAR).path + "/";
  // Include a similarly named unrelated child to prove removal is bounded.
  b.empty(RADAR + "/ThemeFillAnnotation");
  for (let i = 0; i < 110; i++) for (const p of ["ThemeFill", "ThemeFillAlt"]) {
    if (!b.find(`${RADAR}/${p}${i}`)) b.empty(`${RADAR}/${p}${i}`);
  }
  for (let i = 0; i < 6; i++) {
    for (const n of [`ThemeEdge${i}`, `ThemeSpoke${i}`, ...[1, 2, 3, 4].map(r => `ThemeGrid${r}_${i}`)]) {
      if (!b.find(`${RADAR}/${n}`)) b.empty(`${RADAR}/${n}`);
    }
  }
  const before = structuredClone(b.build());
  const expected = structuredClone(before);
  expected.ContentProto.Entities = expected.ContentProto.Entities.filter(e => !(e.path.startsWith(prefix) && LEGACY.test(e.path.slice(prefix.length))));
  for (const e of expected.ContentProto.Entities) {
    if (!e.path.startsWith(prefix)) continue;
    const name = e.path.slice(prefix.length);
    if (/^(?:ValueFill|ValueOutline|Ring[1-4]|Spoke[0-5])$/.test(name)) e.jsonString.enable = true;
    if (/^(?:Ring[1-4]|Spoke[0-5])$/.test(name)) {
      const line = e.jsonString['@components'].find(x => x['@type'] === 'MOD.Core.LineGUIRendererComponent');
      line.Enable = true;
      const rgb = name.startsWith('Ring') ? [188, 215, 239] : [208, 227, 242];
      for (const p of line.Points) {
        p.Color = { r: rgb[0] / 255, g: rgb[1] / 255, b: rgb[2] / 255, a: 1 };
        p.Width = name.startsWith('Ring') ? 1.5 : 1;
      }
    }
  }
  applyMaintenanceRadarGeometry(b);
  assert.equal(before.ContentProto.Entities.length - b.listEntities().length, 256);
  assert.deepEqual(b.build(), expected); // Includes all UUIDs, axis labels, points, anchors and other UI.
  for (const name of ['ValueFill', 'ValueOutline']) assert.equal(b.find(`${RADAR}/${name}`).jsonString.enable, true);
  applyMaintenanceRadarGeometry(b);
  assert.deepEqual(b.build(), expected);
});

test("enlarged gallery portraits fit their clipping viewport and stay above the name band", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const card = "ScreenRoot/Window/Gallery/RosterGrid/Template/MotionContent";
  const U = "MOD.Core.UITransformComponent";
  const transform = leaf => b.getComponent(`${card}/${leaf}`, U);
  const verticalBounds = (t, offset = 0) => {
    const scale = t.UIScale.y;
    const y = offset + t.anchoredPosition.y;
    return [y - t.RectSize.y * t.Pivot.y * scale, y + t.RectSize.y * (1 - t.Pivot.y) * scale];
  };
  // Reproduce the actual regression: moving an enlarged child down while retaining the old mask.
  b.patch(`${card}/Avatar`, { pos: [0, 48], rect_size: [158, 120] });
  b.patch(`${card}/Avatar/Portrait`, { pos: [0, -22] });
  b.patchComponent(`${card}/Avatar/Portrait`, U, { UIScale: { x: 1.3, y: 1.3, z: 1 } });
  assert.ok(verticalBounds(transform("Avatar/Portrait"), 48)[0] < verticalBounds(transform("Avatar"))[0]);

  applyMaintenanceGalleryProfile(b);
  const viewport = transform("Avatar");
  const portrait = transform("Avatar/Portrait");
  assert.equal(portrait.anchoredPosition.y, -4.5, "the avatar sits another 6px lower within its existing viewport");
  const [low, high] = verticalBounds(viewport);
  const [portraitLow, portraitHigh] = verticalBounds(portrait, viewport.anchoredPosition.y);
  const band = transform("Band");
  const [, bandTop] = verticalBounds(band);
  assert.ok(portraitLow >= low && portraitHigh <= high, "the mask must contain the whole enlarged portrait");
  assert.ok(portraitLow >= bandTop, "the name band must not cover the feet");
  const [nameLow] = verticalBounds(transform("Band/Name"), band.anchoredPosition.y);
  const [, starHigh] = verticalBounds(transform("AbilityRating"));
  assert.ok(nameLow >= starHigh, "larger stars must not cover the larger name text");
  assert.equal(b.getComponent(`${card}/Avatar`, "MOD.Core.MaskComponent").Enable, true);
  const first = structuredClone(b.build());
  applyMaintenanceGalleryProfile(b);
  assert.deepEqual(b.build(), first, "reapplying the gallery patch must preserve ids and geometry");
});

test("gallery detail button keeps its visual and touch bounds inside the quick panel after repositioning", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const quick = "ScreenRoot/Window/Gallery/Quick";
  const U = "MOD.Core.UITransformComponent";
  // Reproduce a lost compact scale, which turns the authored 925px button into an oversized one.
  b.patchComponent(quick + "/Detail", U, {
    UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 },
  });
  applyMaintenanceGalleryProfile(b);
  const panel = b.getComponent(quick, U);
  const button = b.getComponent(quick + "/Detail", U);
  const touch = b.getComponent(quick + "/Detail/TouchArea", U);
  const caption = b.getComponent(quick + "/Radar/ScaleLabel", U);
  const radar = b.getComponent(quick + "/Radar", U);
  const width = button.RectSize.x * button.UIScale.x;
  const height = button.RectSize.y * button.UIScale.y;
  const touchHeight = touch.RectSize.y * touch.UIScale.y * button.UIScale.y;
  assert.ok(width <= panel.RectSize.x - 40, "the visual button must retain side margins");
  assert.ok(height <= 88, "the button must not expand into a giant panel");
  assert.ok(touchHeight >= 88, "the compact button must retain its touch target");
  assert.ok(button.anchoredPosition.y - touchHeight / 2 >= -panel.RectSize.y / 2);
  const captionBottom = radar.anchoredPosition.y + caption.anchoredPosition.y - caption.RectSize.y / 2;
  assert.ok(button.anchoredPosition.y + height / 2 < captionBottom, "the button must not cover the radar caption");
  const level = b.getComponent("ScreenRoot/Window/Gallery/RosterGrid/Template/MotionContent/Level", U);
  assert.deepEqual(level.AnchorsMin, { x: 0, y: 1 });
  assert.ok(level.anchoredPosition.x <= 12);
  assert.equal(b.getComponent("ScreenRoot/Window/Gallery/RosterGrid/Template/MotionContent/Level", "MOD.Core.TextGUIRendererComponent").HorizontalAlignment, 1);
});
