"use strict";

// Project policy, separate from the managed MSW builder. Asset borders live in
// resource storage; renderer Type alone cannot manufacture missing borders.
const { R } = require("./dungeon_explorers_theme.cjs");
const blue = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const TRANSFORM = "MOD.Core.UITransformComponent";
const TEXT = "MOD.Core.TextGUIRendererComponent";
const surfaceRoles = ["panel", "modal", "inner", "paper", "menu", "tooltip",
  "button", "primary", "secondary", "danger", "disabled", "ok", "buy",
  "tab", "tabSelected", "select", "characterSlot", "characterSelected", "shopCard"];
const surfaces = new Set(surfaceRoles.map(key => R[key]));
for (const asset of blue.assets) {
  if (/^(panel-|header-)/.test(asset.id) || /^button-(secondary|primary|accent|danger)$/.test(asset.id)) surfaces.add(asset.ruid);
}
const blueButtons = new Set(blue.assets.filter(a => /^button-/.test(a.id)).map(a => a.ruid));
const slicedButtons = new Set(blue.assets.filter(a => /^button-(secondary|primary|accent|danger)(-safe)?$/.test(a.id)).map(a => a.ruid));
// Compact 64x72 copies (28px borders) whose seams are eased: Sliced at any size with
// no runtime compensation. `safeButtonFor` maps an original button RUID to its copy.
const safeButtonFor = Object.fromEntries(blue.assets.filter(a => /^button-.*-safe$/.test(a.id) && a.replaces).map(a => [a.replaces, a.ruid]));
const safeButtons = new Set(Object.values(safeButtonFor));
// Same recipe for the 40px-border panels (build-slice-safe-panels.py): chips and rows shorter or
// narrower than 80 overlapped the slices and drew cross seams (2026-10-03).
const safePanelFor = Object.fromEntries(blue.assets.filter(a => /^panel-.*-safe$/.test(a.id) && a.replaces).map(a => [a.replaces, a.ruid]));
// These are complete, fixed artwork (including the short socket row), not
// resizable frames. Small target rectangles exposed visible slice seams in Maker.
const simpleAssets = new Set(blue.assets.filter(a =>
  ["slot-empty", "slot-selected", "slot-dark", "chip-navy", "panel-row-ivory"].includes(a.id)).map(a => a.ruid));
const blueWindow = blue.assets.find(a => a.id === "panel-window").ruid;
function usesWholeImage(entity, sprite) {
  if (blueButtons.has(sprite.ImageRUID.DataId) && !slicedButtons.has(sprite.ImageRUID.DataId)) return true;
  // The operations grid row is 1384 wide; whole-image stretching smeared its rounded ends over the first column.
  if (entity.path === "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/PageHost/GridPage/RowTemplate") return false;
  if (entity.path.startsWith('/ui/OperationsAdminUI/')
      && (blueButtons.has(sprite.ImageRUID.DataId)
        || sprite.ImageRUID.DataId === blue.assets.find(a => a.id === 'panel-row').ruid)) return true;
  // Mission rows and milestone cards are wide frames; whole-image stretching thickened
  // their rounded sides until icons and buttons looked like they left the row.
  if (/^\/ui\/QuestAchievementUI\/.*\/(ItemTemplate|Milestone\d)$/.test(entity.path)) return false;
  // Socket rows are 46 units tall but ~400 wide; whole-image scaling smeared their rounded ends.
  if (/\/CurrentPanel\/Engraving\d$/.test(entity.path)) return false;
  if (/^\/ui\/(ShopUI|TransferMarketUI|FacilityManagementUI|QuestAchievementUI|ExpeditionDispatchUI)\//.test(entity.path)
      && sprite.ImageRUID.DataId === blue.assets.find(a=>a.id==='panel-row').ruid) return true;
  if (entity.path.startsWith('/ui/HeadquartersUI/SettingsRoot/') && blueButtons.has(sprite.ImageRUID.DataId)) return true;
  // Reference-screen controls reuse the complete HOME glossy artwork. Slicing
  // the short buttons stretches their highlight into visible horizontal seams.
  if (/^\/ui\/(ShopUI|TransferMarketUI|FacilityManagementUI|QuestAchievementUI|ExpeditionDispatchUI)\//.test(entity.path)
      && blueButtons.has(sprite.ImageRUID.DataId)) return true;
  if (/^\/ui\/(CharacterDetailUI\/ScreenRoot\/Window\/AppearanceLayout|HeadquartersUI\/SettingsRoot)\//.test(entity.path)
      && blueButtons.has(sprite.ImageRUID.DataId)) return true;
  if (simpleAssets.has(sprite.ImageRUID.DataId)) return true;
  if (/\/CharacterTab\/DetailPanel\/Radar\/Theme(?:Grid|Spoke|Edge|Fill)/.test(entity.path)) return true;
  // Member detail controls are short, complete glossy artwork. Large enclosing
  // panels retain slicing; slicing these small controls exposes gradient seams.
  if (/^\/ui\/ExpeditionMaintenanceUI\/ScreenRoot\/Window\/(CharacterTab|GrowthTab|MemberChrome)\//.test(entity.path)
      && (blueButtons.has(sprite.ImageRUID.DataId)
        || sprite.ImageRUID.DataId === blue.assets.find(a => a.id === 'panel-row').ruid
        || /\/MemberChrome\/Header$/.test(entity.path))) return true;
  if (entity.path === "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/FacilityPanel/ThemeHeader") return true;
  if (entity.path.startsWith("/ui/HeadquartersUI/") && /Button$/.test(entity.path)
      && blueButtons.has(sprite.ImageRUID.DataId)) return true;
  return entity.path.startsWith("/ui/ExpeditionMaintenanceUI/")
    && /\/Gallery\/(?:RosterGrid\/Template(?:\/MotionContent)?|Cards\/Card\d+)$/.test(entity.path)
    && sprite.ImageRUID.DataId === blueWindow;
}
const warehouse = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/";
const compactPaths = new Set([
  ...["WEAPON", "ARMOR", "ACCESSORY", "CONSUMABLE", "MATERIAL", "SKILL_STONE"].map(x => warehouse + "WarehouseTabs/" + x),
  warehouse + "EquipmentTab/EngravingButton", warehouse + "EquipmentTab/DismantleButton",
]);

function classify(entity, sprite) {
  if (entity.path.startsWith("/ui/ReferenceUI/")) return "reference";
  if (!sprite?.ImageRUID?.DataId || sprite.Color?.a === 0) return "invisible";
  // Filled includes the deliberate bottom-half crop on the roster name band.
  // Gauge value semantics and tiled artwork require separate migrations.
  if (sprite.Type === 3 || sprite.Type === 2) return "fill-or-tile";
  if (/\/(Icon|ItemIcon|EquipmentIcon|Preview|IconBox)$/.test(entity.path)) return "image";
  // Fixed combat-inspection controls must never be converted back to nine-slicing.
  if (/^\/ui\/ExpeditionPresentationUI\/.*\/Inspection\/(Boss|Selected)\/(Action|StatsNext|Page)$/.test(entity.path)) return "fixed-art";
  // Preserve nine-slicing; the runtime presenter protects small controls from
  // compressing the center between the asset's top/bottom borders.
  if (slicedButtons.has(sprite.ImageRUID.DataId)) return "surface";
  if (usesWholeImage(entity, sprite)) return "fixed-art";
  return surfaces.has(sprite.ImageRUID.DataId) ? "surface" : "image";
}

function compactButton(builder, entity) {
  const path = entity.path;
  const t = builder.getComponent(path, TRANSFORM);
  const scale = t.UIScale || t.Scale || { x: 1, y: 1, z: 1 };
  if (Math.abs(scale.x - 0.4) < 0.0001 && Math.abs(scale.y - 0.4) < 0.0001) {
    // Maker can prefer the serialized Scale field; repair it without scaling twice.
    builder.patchComponent(path, TRANSFORM, {
      UIScale: { x: 0.4, y: 0.4, z: 1 }, Scale: { x: 0.4, y: 0.4, z: 1 },
    });
    return true;
  }
  if (scale.x !== 1 || scale.y !== 1) throw new Error(`Review non-unit compact button scale: ${path}`);
  const children = builder.listEntities().filter(e => e.path.startsWith(path + "/"));
  for (const child of children) {
    if (!/^ThemeLeaf(?:Left|Right)?$/.test(child.name)) throw new Error(`Compact button needs child-layout review: ${child.path}`);
    const ct = builder.getComponent(child.path, TRANSFORM);
    if (ct.AnchorsMin.x !== ct.AnchorsMax.x || ct.AnchorsMin.y !== ct.AnchorsMax.y) throw new Error(`Review stretched child: ${child.path}`);
  }
  const text = builder.getComponent(path, TEXT);
  if (text?.SizeFit) throw new Error(`Compact button must have fixed text bounds: ${path}`);
  const factor = 2.5;
  builder.patch(path, { rect_size: [t.RectSize.x * factor, t.RectSize.y * factor] });
  builder.patchComponent(path, TRANSFORM, {
    UIScale: { x: 0.4, y: 0.4, z: 1 }, Scale: { x: 0.4, y: 0.4, z: 1 },
  });
  for (const child of children) {
    const ct = builder.getComponent(child.path, TRANSFORM);
    const cs = ct.UIScale || { x: 1, y: 1, z: 1 };
    builder.patch(child.path, { pos: [ct.anchoredPosition.x * factor, ct.anchoredPosition.y * factor] });
    const compensated = { x: cs.x * factor, y: cs.y * factor, z: cs.z };
    builder.patchComponent(child.path, TRANSFORM, { UIScale: compensated, Scale: compensated });
  }
  if (text) {
    const updates = {};
    for (const key of ["FontSize", "MinSize", "MaxSize"]) if (typeof text[key] === "number") updates[key] = text[key] * factor;
    if (text.Padding) updates.Padding = Object.fromEntries(Object.entries(text.Padding).map(([k,v]) => [k, typeof v === "number" ? v * factor : v]));
    builder.patchComponent(path, TEXT, updates);
  }
  return true;
}

function inspect(builder) {
  return builder.listEntities().flatMap(entity => {
    const sprite = builder.getComponent(entity.path, SPRITE);
    if (!sprite) return [];
    const role = classify(entity, sprite);
    const t = builder.getComponent(entity.path, TRANSFORM);
    const compact = compactPaths.has(entity.path) && blueButtons.has(sprite.ImageRUID.DataId);
    const wrongScale = compact && (t.UIScale?.x !== 0.4 || t.UIScale?.y !== 0.4 || t.Scale?.x !== 0.4 || t.Scale?.y !== 0.4);
    const expectedType = role === "fixed-art" ? 0 : role === "surface" ? 1 : sprite.Type;
    return [{ path: entity.path, role, ruid: sprite.ImageRUID?.DataId || "", type: sprite.Type,
      expectedType, needsType: sprite.Type !== expectedType, needsCompact: wrongScale }];
  });
}

function applyPolicy(builder) {
  const changes = [];
  for (const item of inspect(builder)) {
    if (item.needsType) builder.patchComponent(item.path, SPRITE, { Type: item.expectedType });
    if (item.needsCompact) compactButton(builder, { path: item.path });
    if (item.needsType || item.needsCompact) changes.push(item);
  }
  return changes;
}

module.exports = { SPRITE, TRANSFORM, TEXT, surfaces, blueButtons, slicedButtons, safeButtons, safeButtonFor, safePanelFor, compactPaths, classify, inspect, applyPolicy };
