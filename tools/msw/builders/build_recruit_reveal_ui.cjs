"use strict";
// New-member reveal overlay (2026-10-03). An enlistment envelope flies in and the player tears its top strip
// open; light bursts out, then a signed contract lands on the left and the member profile on the right
// (star rating, stat hexagon, personality, unique and general skills). The door intro that was compared with
// it was dropped on 2026-10-04; this builder deletes its entities and the comparison chip from older files.
// Art: the 17 `recruit-*` parts plus blue-sky skins in Docs/Assets/HomeBlueSoftVolumeAssets.json (group D3vBO).
// RecruitRevealUILogic owns all motion; this file only authors the resting layout. Idempotent.
// Usage: node tools/msw/builders/build_recruit_reveal_ui.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "RecruitRevealUI" + ".ui");
const MLUA = path.join(root, "RootDesk/MyDesk/Character/UI/RecruitRevealUILogic.mlua");
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const assetRows = fs.readFileSync(path.join(root, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv"), "utf8").split(/\r?\n/);
const assetRuid = key => (assetRows.find(line => line.startsWith(key + ",")) || "").split(",")[6] || "";
const STAR_GOLD = assetRuid("UI.CHARACTER_ABILITY.GOLD"), STAR_OUTLINE = assetRuid("UI.CHARACTER_ABILITY.OUTLINE");
if (!STAR_GOLD || !STAR_OUTLINE) throw new Error("character ability star RUIDs missing from PresentationAssetData.csv");
const SQUARE = "2860136c06ab075439721c027de365af";
// Maintenance skill-box frame and the item-detail icon placeholder (same art as the maintenance skill boxes).
const SKILL_BOX = "59fb364bec784f429d532d04db8d221a", SKILL_ICON_PLACEHOLDER = "4f30579266774c469f4b867cecb74f10";
const navy = "#173D67", ink = "#2B2218", blueInk = "#2F5E9E", slate = "#4A5A70";
const RAY_PIVOT = [0.5, 64 / 1024]; // god-rays origin (512,960) in a 1024 canvas

// Shares the celebration layer with RewardAcquireUI (43): the two never open together and each re-sorts itself
// to the front at open, while PopupGroup/ToastGroup stay the top two groups (audit_ui_qa OVERLAY_ORDER).
// Re-runs upsert the existing tree so entity UUIDs (and the injected bindings) stay stable.
const GROUP_ORDER = 43;
const b = fs.existsSync(FILE) ? UIBuilder.read(FILE) : new UIBuilder("RecruitRevealUI", GROUP_ORDER, true);
b.patchComponent("/", "MOD.Core.UIGroupComponent", { GroupOrder: GROUP_ORDER });
b.patch("/", { display_order: GROUP_ORDER });

function canvas(p) {
  b.upsertComponent(p, "MOD.Core.CanvasGroupComponent", {
    "@type": "MOD.Core.CanvasGroupComponent", GroupAlpha: 1, Interactable: true, BlocksRaycasts: true, Enable: true,
  });
}
function art(p, id, options = {}) {
  if (!r[id]) throw new Error(`asset id missing from manifest: ${id}`);
  b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", raycast: false, ...options });
}
function skin(p, id, options = {}) {
  art(p, id, { sprite_type: 1, ...options });
}
function filled(p, origin, amount) {
  b.patchComponent(p, S, { Type: 3, FillMethod: 0, FillOrigin: origin, FillAmount: amount, PreserveSprite: 0 });
}
function rotate(p, degrees) {
  const half = (degrees * Math.PI) / 360;
  b.patchComponent(p, U, { QuaternionRotation: { x: 0, y: 0, z: Math.sin(half), w: Math.cos(half) } });
}
function label(p, options) {
  const size = options.size;
  b.text(p, "", {
    pos: options.pos || [0, 0], rect_size: options.rect_size, size, color: options.color || "#FFFFFF",
    bold: options.bold !== false, alignment: options.alignment ?? 4,
    outline: Boolean(options.outline), outline_color: options.outline, outline_width: options.outline ? 3 : undefined,
  });
  b.patchComponent(p, T, { Font: "Maple", BestFit: true, MinSize: options.min || Math.max(12, size - 10), MaxSize: size, Overflow: 1 });
}
function button(p, skinId, pos, size, fontSize) {
  b.button(p, "", { image_ruid: r[skinId], sprite_type: 1, bg_color: "#FFFFFF", pos, rect_size: size, font_size: fontSize, color: "#FFFFFF" });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: Math.max(14, fontSize - 8), MaxSize: fontSize,
    OutlineWidth: 2, OutlineColor: { r: 0.09, g: 0.24, b: 0.4, a: 1 } });
}
function touchSurface(p, pos, size) {
  b.sprite(p, { image_ruid: SQUARE, sprite_type: 1, color: "#FFFFFF", alpha: 0, raycast: true, pos, rect_size: size });
  b.upsertComponent(p, "MOD.Core.UITouchReceiveComponent", { "@type": "MOD.Core.UITouchReceiveComponent", Enable: true });
}
function fans(p, pos, size) {
  b.empty(p, { pos, rect_size: [10, 10] });
  [0, 120, 240].forEach((angle, index) => {
    art(`${p}/Fan${index + 1}`, "recruit-god-rays", { pivot: RAY_PIVOT, pos: [0, 0], rect_size: [size, size], alpha: 0 });
    rotate(`${p}/Fan${index + 1}`, angle);
  });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
canvas("ScreenRoot");
// Tap target for settle/close; the alpha animates from 0 to 0.82 at open.
b.button("ScreenRoot/Dim", "", { rect_size: [7680, 4320], bg_color: { r: 0.03, g: 0.06, b: 0.15, a: 0 }, image_ruid: SQUARE, sprite_type: 1 });
b.patchComponent("ScreenRoot/Dim", "MOD.Core.ButtonComponent", { Transition: 0 });

// ---- Intro: envelope ------------------------------------------------------------------------------
b.empty("ScreenRoot/Intro", { rect_size: [1920, 1080] });
canvas("ScreenRoot/Intro");
const E = "ScreenRoot/Intro/Envelope";
b.empty(E, { pos: [0, -10], rect_size: [800, 520] });
canvas(E);
art(`${E}/Trail`, "recruit-speed-lines", { pos: [-760, 10], rect_size: [900, 450], alpha: 0 });
art(`${E}/Rays`, "recruit-god-rays", { pivot: RAY_PIVOT, pos: [0, 228], rect_size: [1024, 1024], alpha: 0 });
art(`${E}/Leak`, "recruit-leak-glow", { pos: [0, 228], rect_size: [800, 128], alpha: 0 });
filled(`${E}/Leak`, 0, 0);
art(`${E}/Body`, "recruit-envelope-body", { rect_size: [800, 520] });
// Paper top edge sits at y=+224; the torn band's y=30 and the strip's bottom (y=84) are aligned to it.
art(`${E}/Torn`, "recruit-envelope-torn-edge", { pos: [0, 230], rect_size: [800, 48] });
filled(`${E}/Torn`, 0, 0);
art(`${E}/Strip`, "recruit-envelope-strip", { pos: [0, 250], rect_size: [800, 96] });
filled(`${E}/Strip`, 1, 1);
art(`${E}/Curl`, "recruit-envelope-curl", { pos: [-384, 258], rect_size: [96, 96], enable: false });
art(`${E}/Seal`, "recruit-wax-seal", { pos: [0, -40], rect_size: [200, 200] });
art(`${E}/Seal/Gloss`, "recruit-wax-seal-gloss", { rect_size: [200, 200] });
b.empty(`${E}/Scraps`, { rect_size: [800, 520] });
for (let i = 1; i <= 6; i += 1) art(`${E}/Scraps/Scrap${i}`, "recruit-paper-scrap", { pos: [0, 236], rect_size: [44, 44], alpha: 0 });
touchSurface(`${E}/TearTouch`, [0, 30], [1000, 640]);
art(`${E}/Hand`, "recruit-hand-hint", { pos: [-304, 196], rect_size: [150, 150], alpha: 0 });
// Retired door intro and its comparison chip; upserts never delete, so older files drop them here.
for (const retired of ["ScreenRoot/Intro/Door", "ScreenRoot/StyleChip"]) if (b.find(retired)) b.remove(retired);

b.empty("ScreenRoot/Intro/HeadlineGroup", { pos: [0, 452], rect_size: [1000, 90] });
canvas("ScreenRoot/Intro/HeadlineGroup");
label("ScreenRoot/Intro/HeadlineGroup/Headline", { rect_size: [1000, 90], size: 46, min: 30, outline: navy });
b.empty("ScreenRoot/Intro/PromptGroup", { pos: [0, -478], rect_size: [1300, 70] });
canvas("ScreenRoot/Intro/PromptGroup");
label("ScreenRoot/Intro/PromptGroup/Prompt", { rect_size: [1300, 70], size: 32, min: 22, outline: navy });

// ---- Reveal: burst, contract, profile -------------------------------------------------------------
const R = "ScreenRoot/Reveal";
b.empty(R, { rect_size: [1920, 1080], enable: false });
canvas(R);
fans(`${R}/Burst`, [-450, 60], 1400);

const C = `${R}/Contract`;
b.empty(C, { pos: [-450, 10], rect_size: [660, 880] });
canvas(C);
art(`${C}/Paper`, "recruit-contract-paper", { rect_size: [660, 880] });
label(`${C}/Title`, { pos: [0, 344], rect_size: [360, 52], size: 32, min: 22, color: "#1F3360" });
b.empty(`${C}/Portrait`, { pos: [0, 120], rect_size: [340, 400] });
b.patchComponent(`${C}/Portrait`, U, { UIScale: { x: 0.9, y: 0.9, z: 1 } });
art(`${C}/Portrait/Backdrop`, "recruit-portrait-backdrop", { pos: [0, 5], rect_size: [260, 330] });
b.avatar(`${C}/Portrait/Avatar`, { pos: [0, -158], pivot: [0.5, 0], rect_size: [240, 290], preserve_avatar: 1, raycast: false, enable: false });
// Apply() requires CostumeManagerComponent; UIBuilder.avatar alone is not enough.
if (!b.hasComponent(`${C}/Portrait/Avatar`, "MOD.Core.CostumeManagerComponent")) {
  const slots = ["Body", "Hair", "Face", "Cap", "Cape", "Coat", "Longcoat", "Pants", "Glove", "Shoes", "OneHandedWeapon",
    "TwoHandedWeapon", "SubWeapon", "FaceAccessory", "EyeAccessory", "EarAccessory", "Ear"];
  b.addComponent(`${C}/Portrait/Avatar`, "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent", DefaultEquipUserId: "", UseCustomEquipOnly: true, Enable: true,
    ...Object.fromEntries(slots.map(slot => [`Custom${slot}Equip`, ""])),
  });
}
b.setComponentEnabled(`${C}/Portrait/Avatar`, U, true);
art(`${C}/Portrait/Frame`, "recruit-portrait-frame", { rect_size: [340, 400] });
art(`${C}/Ribbon`, "recruit-grade-ribbon", { pos: [0, -62], rect_size: [400, 98] });
canvas(`${C}/Ribbon`);
label(`${C}/Ribbon/Label`, { pos: [0, 4], rect_size: [300, 46], size: 28, min: 18, outline: "#3B3B3B" });
b.empty(`${C}/Lines`, { pos: [0, -178], rect_size: [600, 140] });
canvas(`${C}/Lines`);
label(`${C}/Lines/Name`, { pos: [0, 38], rect_size: [580, 50], size: 40, min: 26, color: ink });
label(`${C}/Lines/Join`, { pos: [0, -4], rect_size: [580, 36], size: 26, min: 18, color: blueInk });
label(`${C}/Lines/Clause`, { pos: [0, -44], rect_size: [580, 30], size: 20, min: 14, color: "#5A5246", bold: false });
art(`${C}/Signature`, "recruit-signature", { pos: [138, -306], rect_size: [250, 83] });
filled(`${C}/Signature`, 0, 0);
label(`${C}/SignLabel`, { pos: [138, -358], rect_size: [240, 26], size: 18, min: 13, color: "#5A6B88", bold: false });
art(`${C}/Stamp`, "recruit-stamp", { pos: [-175, -325], rect_size: [150, 150] });
canvas(`${C}/Stamp`);
rotate(`${C}/Stamp`, -12);
label(`${C}/Stamp/Label`, { rect_size: [110, 56], size: 30, min: 18, color: "#C8322A" });

const I = `${R}/Info`;
b.empty(I, { pos: [470, 4], rect_size: [860, 820] });
canvas(I);
skin(`${I}/Panel`, "panel-content-safe", { rect_size: [860, 820] });
skin(`${I}/Header`, "header-blue", { pos: [0, 366], rect_size: [820, 64] });
label(`${I}/Header/Title`, { rect_size: [760, 52], size: 30, min: 20 });
// Same five-star sprite contract as the maintenance character detail (CharacterAbilityStarPresenterLogic).
b.empty(`${I}/Rating`, { pos: [0, 262], rect_size: [252, 44], enable: false });
for (let i = 1; i <= 5; i += 1) {
  const star = `${I}/Rating/Star${i}`;
  b.sprite(star, { pos: [(i - 3) * 52, 0], rect_size: [44, 44], image_ruid: STAR_OUTLINE, sprite_type: 0,
    color: { r: 0.22, g: 0.27, b: 0.35, a: 1 }, raycast: false });
  [["Unavailable", STAR_GOLD, 1, { r: 0.24, g: 0.24, b: 0.24, a: 1 }], ["Potential", STAR_OUTLINE, 0, { r: 0.45, g: 0.52, b: 0.62, a: 1 }],
    ["Current", STAR_GOLD, 0, { r: 1, g: 1, b: 1, a: 1 }]].forEach(([name, ruid, origin, color], order) => {
    b.sprite(`${star}/${name}`, { rect_size: [44, 44], image_ruid: ruid, sprite_type: 3, fill_method: 0, color: "#FFFFFF", raycast: false, enable: false });
    b.patchComponent(`${star}/${name}`, S, { FillOrigin: origin, FillAmount: 0, PreserveSprite: 0, Color: color });
    b.patch(`${star}/${name}`, { display_order: order + 1 });
  });
}
label(`${I}/Rating/Label`, { pos: [0, 35], rect_size: [360, 24], size: 18, min: 13, color: slate });
label(`${I}/Rating/Values`, { pos: [0, -34], rect_size: [360, 24], size: 18, min: 13, color: slate, bold: false });
label(`${I}/StatsTitle`, { pos: [-195, 190], rect_size: [300, 32], size: 22, min: 16, color: navy });
// Ring4 is an invisible radius reference (120); the strip grid, value outline and scan-row fill spawn at runtime.
b.empty(`${I}/Radar`, { pos: [-195, 0], rect_size: [240, 240] });
b.empty(`${I}/Radar/Fill`, { rect_size: [240, 240] });
b.empty(`${I}/Radar/Ring4`, { rect_size: [240, 240] });
[[0, 150], [-158, 74], [-158, -74], [0, -150], [158, -74], [158, 74]].forEach((pos, index) =>
  label(`${I}/Radar/Axis${index + 1}`, { pos, rect_size: [104, 26], size: 18, min: 12, color: slate }));
b.empty(`${I}/Personality`, { pos: [210, 120], rect_size: [380, 200] });
label(`${I}/Personality/Title`, { pos: [0, 70], rect_size: [380, 30], size: 22, min: 16, color: navy, alignment: 3 });
label(`${I}/Personality/Name`, { pos: [0, 36], rect_size: [380, 36], size: 28, min: 18, color: blueInk, alignment: 3 });
label(`${I}/Personality/Desc`, { pos: [0, -26], rect_size: [380, 80], size: 19, min: 13, color: slate, alignment: 0, bold: false });
b.empty(`${I}/Unique`, { pos: [210, -80], rect_size: [380, 200] });
label(`${I}/Unique/Title`, { pos: [0, 60], rect_size: [380, 30], size: 22, min: 16, color: navy, alignment: 3 });
skin(`${I}/Unique/IconFrame`, "slot-empty", { pos: [-158, 10], rect_size: [76, 76], sprite_type: 0 });
art(`${I}/Unique/Icon`, "icon-info", { pos: [-158, 10], rect_size: [62, 62] });
label(`${I}/Unique/Name`, { pos: [40, 22], rect_size: [300, 32], size: 24, min: 15, color: blueInk, alignment: 3 });
label(`${I}/Unique/Stage`, { pos: [40, -6], rect_size: [300, 24], size: 17, min: 12, color: slate, alignment: 3, bold: false });
label(`${I}/Unique/Desc`, { pos: [0, -60], rect_size: [380, 64], size: 17, min: 12, color: slate, alignment: 0, bold: false });
b.empty(`${I}/General`, { pos: [0, -290], rect_size: [820, 220] });
label(`${I}/General/Title`, { pos: [-300, 92], rect_size: [200, 30], size: 22, min: 16, color: navy, alignment: 3 });
label(`${I}/General/Empty`, { pos: [0, 20], rect_size: [760, 40], size: 20, min: 14, color: slate, bold: false });
// General skills are five square icon slots like the maintenance skill boxes (2026-10-10); the wide name chips
// they replaced read as empty. RecruitRevealContentPresenterLogic paints the box colour and icon, and hovering
// (tapping on mobile) opens the shared skill card below.
for (let index = 1; index <= 5; index++) {
  const chip = `${I}/General/Chip${index}`;
  if (b.find(chip)) b.remove(chip);
  const slot = `${I}/General/Slot${index}`;
  b.sprite(slot, { anchor: "middle-center", pos: [(index - 3) * 104, 24], rect_size: [88, 88], pivot: [0.5, 0.5],
    image_ruid: SKILL_BOX, sprite_type: 1, color: { r: 0.376, g: 0.392, b: 0.42, a: 1 }, raycast: true });
  if (!b.hasComponent(slot, "MOD.Core.UITouchReceiveComponent")) b.addComponent(slot, "MOD.Core.UITouchReceiveComponent");
  b.sprite(`${slot}/Inset`, { anchor: "middle-center", pos: [0, 0], rect_size: [72, 72], pivot: [0.5, 0.5],
    image_ruid: SKILL_BOX, sprite_type: 1, color: "#FFFFFF" });
  b.sprite(`${slot}/Icon`, { anchor: "middle-center", pos: [0, 0], rect_size: [64, 64], pivot: [0.5, 0.5],
    image_ruid: SKILL_ICON_PLACEHOLDER, sprite_type: 0, color: "#FFFFFF" });
}

button(`${R}/Confirm`, "button-primary-safe", [470, -472], [300, 88], 30);
canvas(`${R}/Confirm`);
b.empty(`${R}/HintGroup`, { pos: [-450, -490], rect_size: [700, 40] });
canvas(`${R}/HintGroup`);
label(`${R}/HintGroup/Hint`, { rect_size: [700, 40], size: 24, min: 18, outline: navy });
b.basicParticle(`${R}/Particle`, {
  particle_type: 25, color: "#FFE9A8", pos: [-450, 60], rect_size: [400, 400], loop: false, play_on_enable: false,
  particle_size: 1.4, particle_count: 1.4,
});

// Shared skill card, copied component-for-component from the maintenance screen the first time only (re-runs keep
// its UUIDs). It lives under the fixed 1920x1080 Reveal stage: MonsterInfoTooltipPresenterLogic.Position clamps
// the card to its parent's RectSize, and the stretched ScreenRoot (100x100) shrank it to a speck. Siblings are
// created in source display order with contiguous displayOrder values, or Maker drops the children.
if (b.find("ScreenRoot/SkillTooltip")) b.remove("ScreenRoot/SkillTooltip");
const TOOLTIP = `${R}/SkillTooltip`;
if (!b.find(TOOLTIP)) {
  const src = UIBuilder.read(path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui"));
  const srcRoot = "/ui/ExpeditionMaintenanceUI/ScreenRoot/SkillTooltip";
  const order = e => src.find(e.path).jsonString.displayOrder || 0;
  const entities = src.listEntities().filter(e => e.path === srcRoot || e.path.startsWith(srcRoot + "/"))
    .sort((a, c) => (a.path.split("/").length - c.path.split("/").length) || (order(a) - order(c)));
  const nextOrder = {};
  const revealOrder = b.listEntities().filter(e => e.path.split("/").length === b.find(R).path.split("/").length + 1
    && e.path.startsWith(b.find(R).path + "/")).length;
  for (const e of entities) {
    const rel = TOOLTIP + e.path.slice(srcRoot.length);
    const raw = src.find(e.path);
    b.empty(rel, {});
    for (const comp of raw.jsonString["@components"]) b.upsertComponent(rel, comp["@type"], JSON.parse(JSON.stringify(comp)));
    const parent = rel.split("/").slice(0, -1).join("/");
    const displayOrder = e.path === srcRoot ? revealOrder : (nextOrder[parent] = (nextOrder[parent] ?? -1) + 1);
    b.patch(rel, { enable: raw.jsonString.enable !== false, display_order: displayOrder });
  }
}

// The skip control sits above the intro; the logic hides it once light bursts out.
button("ScreenRoot/Skip", "button-secondary-safe", [800, -470], [220, 88], 26);
b.sprite("ScreenRoot/ScreenFlash", { rect_size: [7680, 4320], image_ruid: SQUARE, sprite_type: 1, color: { r: 1, g: 1, b: 1, a: 0 }, raycast: false });

b.write(FILE, {
  lint: true, strict: true,
  bind: {
    mlua: MLUA,
    props: {
      ScreenRoot: "ScreenRoot", Dim: "ScreenRoot/Dim", Intro: "ScreenRoot/Intro", Envelope: E,
      EnvelopeTrail: `${E}/Trail`, EnvelopeRays: `${E}/Rays`, EnvelopeLeak: `${E}/Leak`, EnvelopeTorn: `${E}/Torn`,
      EnvelopeStrip: `${E}/Strip`, EnvelopeCurl: `${E}/Curl`, EnvelopeSeal: `${E}/Seal`, EnvelopeScraps: `${E}/Scraps`,
      TearTouch: `${E}/TearTouch`, EnvelopeHand: `${E}/Hand`,
      HeadlineGroup: "ScreenRoot/Intro/HeadlineGroup", HeadlineText: "ScreenRoot/Intro/HeadlineGroup/Headline",
      PromptGroup: "ScreenRoot/Intro/PromptGroup", PromptText: "ScreenRoot/Intro/PromptGroup/Prompt",
      Reveal: R, Burst: `${R}/Burst`, Contract: C, Avatar: `${C}/Portrait/Avatar`, Ribbon: `${C}/Ribbon`, Lines: `${C}/Lines`,
      Signature: `${C}/Signature`, Stamp: `${C}/Stamp`, Info: I, Rating: `${I}/Rating`, Radar: `${I}/Radar`,
      Confirm: `${R}/Confirm`, HintGroup: `${R}/HintGroup`, HintText: `${R}/HintGroup/Hint`, Particle: `${R}/Particle`,
      Skip: "ScreenRoot/Skip", ScreenFlash: "ScreenRoot/ScreenFlash", SkillTooltip: TOOLTIP,
    },
  },
});
console.log(JSON.stringify({ output: "ui/RecruitRevealUI", entities: b.listEntities().length }));
