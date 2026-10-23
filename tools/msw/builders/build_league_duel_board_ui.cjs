"use strict";
// League duel placement board parts (2026-10-23), under ExpeditionPresentationUI PlacementBoardRoot/BoardFrame:
//   DuelHand      bottom card strip of every member (horizontal RecycleScrollView, drag to scroll). Its card is the
//                 league lineup card (LeagueEntryUI MemberScroll/ItemTemplate) copied and scaled to 0.82 so the
//                 strip fits under the bottom grid row; MemberSelectionPanelPresenterLogic paints it as on that screen.
//   DuelHeader    top line: match title and the placed count / hint.
//   DuelCountdown big 3-2-1 number with a sub line (opponent reveal / waiting for the result).
//   DuelRoundBanner "Round N!" before each game of a Diamond best of three.
//   DuelFog       hidden tiers: fog over the opponent half that clears after the start, before the 3-2-1.
// The countdown number and the round banner share one embossed word: an amber Shade copy a few pixels under a
// yellow-to-orange Face, so the word reads as a raised block.
// Runtime: LeagueDuelBoardUILogic. Re-running re-copies the card and re-asserts the layout.
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const assets = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");

const root = path.resolve(__dirname, "../../..");
const EXT = String.fromCharCode(46) + "ui";
const FILE = path.join(root, "ui", "ExpeditionPresentationUI" + EXT);
const SOURCE = path.join(root, "ui", "LeagueEntryUI" + EXT);
const skins = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const X = "MOD.Core.UITransformComponent", C = "MOD.Core.CanvasGroupComponent";
const F = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame";
const H = `${F}/DuelHand`, CARD = `${H}/Cards/ItemTemplate`;
const SRC_CARD = "ScreenRoot/Window/ContentRoot/MembersStep/MemberScroll/ItemTemplate";
const SCALE = 0.82;
const UUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
// Fog: a dense lilac-white fog bank and a thin white haze (MSW background sprites, near-opaque cores).
const FOG_BANK = "96d9c99896a545bf8ad984e18522ebb9", FOG_DRIFT = "a1a82d42555747f0871f6db802e24976";
const rgba = (r, g, b, a = 1) => ({ r, g, b, a });

const b = UIBuilder.read(FILE);
const src = UIBuilder.read(SOURCE);

function label(p, opts) {
  // Runtime-filled label with a dark outline so it reads over the board art.
  b.text(p, "", { anchor: "middle-center", pos: opts.pos, rect_size: opts.size, size: opts.fs, color: opts.color || "#FFFFFF",
    alignment: opts.align ?? 4, bold: true, outline: true, outline_color: "#10203A", outline_width: opts.outline || 3,
    bestfit: true, min_size: Math.round(opts.fs * 0.7), max_size: opts.fs });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: 1, IsLocalizationKey: false, AllowAutomaticTranslation: false });
  b.patch(p, { localize: false });
}
function canvas(p, blocks) {
  const data = { GroupAlpha: 1, Interactable: blocks === true, BlocksRaycasts: blocks === true };
  if (b.getComponent(p, C)) b.patchComponent(p, C, data); else b.addComponent(p, C, data);
}
function emboss(p, opts) {
  // Runtime-filled embossed word: container (scaled and faded as one) with the Shade under the Face.
  // An older single-text node at this path is replaced by the container.
  if (b.find(p) && b.getComponent(p, T)) b.remove(p);
  b.empty(p, { anchor: "middle-center", pos: opts.pos, rect_size: opts.size });
  canvas(p, false);
  for (const [name, y] of [["Shade", -opts.depth], ["Face", 0]]) {
    const q = `${p}/${name}`;
    b.text(q, "", { anchor: "middle-center", pos: [0, y], rect_size: opts.size, size: opts.fs, color: "#FFFFFF", alignment: 4,
      bold: true, outline: true, outline_color: "#3A1400", outline_width: 0.3, bestfit: true,
      min_size: Math.round(opts.fs * 0.7), max_size: opts.fs });
    b.patchComponent(q, T, { Font: "Maple", FontStyle: 1, IsLocalizationKey: false, AllowAutomaticTranslation: false,
      OutlineWidth: 0.3, FaceDilate: 0.2 });
    b.patch(q, { localize: false });
  }
  // Shade: the dark amber side of the block, with a soft drop shadow under it.
  b.patchComponent(`${p}/Shade`, T, { FontColor: rgba(0.55, 0.2, 0.02), OutlineColor: rgba(0.22, 0.07, 0), ColorGradient: false,
    Underlay: true, UnderlayColor: rgba(0, 0, 0, 0.5), UnderlayOffsetY: -0.8, UnderlaySoftness: 0.5, UnderlayDilate: 0.2 });
  // Face: bright yellow top to deep orange bottom inside a dark brown rim.
  const top = rgba(1, 0.97, 0.62), bottom = rgba(1, 0.58, 0.06);
  b.patchComponent(`${p}/Face`, T, { FontColor: rgba(1, 1, 1), OutlineColor: rgba(0.3, 0.1, 0), ColorGradient: true, GradientMode: 2,
    TopLeftColor: top, TopRightColor: top, BottomLeftColor: bottom, BottomRightColor: bottom, Underlay: false });
  ["Shade", "Face"].forEach((name, index) => b.patch(`${p}/${name}`, { display_order: index }));
}

function copyCard() {
  // Builder-level copy of the lineup card subtree (new entity ids), scaled into the strip.
  const full = `${src.root_path}/${SRC_CARD}`;
  const entities = src.build().ContentProto.Entities.filter(e => e.path === full || e.path.startsWith(full + "/"));
  if (entities.length === 0) throw new Error("league lineup card missing: " + SRC_CARD);
  if (b.find(CARD)) b.remove(CARD);
  for (const entity of entities) {
    const js = entity.jsonString;
    const components = JSON.parse(JSON.stringify(js["@components"] || []));
    for (const component of components) {
      for (const [key, value] of Object.entries(component)) {
        if (typeof value === "string" && UUID.test(value)) throw new Error(`card copy carries a reference ${entity.path}.${key}`);
      }
    }
    const target = CARD + entity.path.slice(full.length);
    b._add(target, entity.componentNames, js.origin ? js.origin.entry_id : null, js.modelId, components, js.enable !== false);
    b.patch(target, { visible: js.visible !== false, localize: js.localize !== false, display_order: js.displayOrder });
    const t = b.getComponent(target, X);
    b.patchComponent(target, X, { anchoredPosition: { x: t.anchoredPosition.x * SCALE, y: t.anchoredPosition.y * SCALE },
      RectSize: { x: t.RectSize.x * SCALE, y: t.RectSize.y * SCALE } });
    const text = b.getComponent(target, T);
    if (text && target !== CARD) {
      const scaled = v => Math.max(12, Math.round((v || 0) * SCALE));
      b.patchComponent(target, T, { FontSize: scaled(text.FontSize), MaxSize: scaled(text.MaxSize || text.FontSize),
        MinSize: scaled(text.MinSize || 12) });
    }
  }
  b.patch(CARD, { enable: false });
}

// Card strip: a dark band across the bottom of the board; the viewport scrolls sideways by drag.
const handEnable = b.find(H) ? b.find(H).jsonString.enable : false;
b.empty(H, { anchor: "middle-center", pos: [0, -430], rect_size: [1180, 176], enable: handEnable });
canvas(H, true);
b.sprite(`${H}/Band`, { anchor: "middle-center", pos: [0, 0], rect_size: [1180, 176], image_ruid: skins["panel-dark"], color: "#FFFFFF",
  alpha: 0.94, sprite_type: 1, raycast: true });
b.patchComponent(`${H}/Band`, S, { Type: 1, Color: { r: 1, g: 1, b: 1, a: 0.94 }, RaycastTarget: true });
b.sprite(`${H}/Cards`, { anchor: "middle-center", pos: [0, 0], rect_size: [1150, 172], image_ruid: skins["panel-inset"], color: "#FFFFFF",
  alpha: 0.35, sprite_type: 1, raycast: true });
b.patchComponent(`${H}/Cards`, S, { Type: 1, Color: { r: 1, g: 1, b: 1, a: 0.35 }, RaycastTarget: true });
copyCard();
b.upsertComponent(`/ui/ExpeditionPresentationUI/${H}/Cards`, "script.RecycleScrollView", {
  ScrollingType: 0, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 32,
  Padding: { x: 10, y: 3, z: 10, w: 3 } });
label(`${H}/Empty`, { pos: [0, 0], size: [900, 60], fs: 26, color: "#C9D6EE" });
// Count chip on the band's top edge: "배치 3 / 5"; the hint sits next to it.
b.sprite(`${H}/CountChip`, { anchor: "middle-center", pos: [-470, 108], rect_size: [220, 50], image_ruid: skins["chip-navy"], color: "#FFFFFF",
  sprite_type: 1, raycast: false });
label(`${H}/CountChip/Text`, { pos: [0, 0], size: [200, 40], fs: 26 });
label(`${H}/Hint`, { pos: [130, 108], size: [900, 40], fs: 22, align: 3, color: "#E4ECFA" });
["Band", "Cards", "Empty", "CountChip", "Hint"].forEach((name, index) => b.patch(`${H}/${name}`, { display_order: index }));

// Header: league match title across the top of the board.
const headerEnable = b.find(`${F}/DuelHeader`) ? b.find(`${F}/DuelHeader`).jsonString.enable : false;
b.empty(`${F}/DuelHeader`, { anchor: "middle-center", pos: [0, 470], rect_size: [1100, 70], enable: headerEnable });
canvas(`${F}/DuelHeader`, false);
b.sprite(`${F}/DuelHeader/Band`, { anchor: "middle-center", pos: [0, 0], rect_size: [1100, 66], color: "#000000", alpha: 0.5, raycast: false });
b.patchComponent(`${F}/DuelHeader/Band`, S, { Color: { r: 0, g: 0, b: 0, a: 0.5 }, RaycastTarget: false });
label(`${F}/DuelHeader/Title`, { pos: [0, 0], size: [1060, 56], fs: 30, color: "#FFE7A8" });

// Countdown: one big embossed number straight over the board (no backdrop), a short sub line under it.
const countEnable = b.find(`${F}/DuelCountdown`) ? b.find(`${F}/DuelCountdown`).jsonString.enable : false;
b.empty(`${F}/DuelCountdown`, { anchor: "middle-center", pos: [0, 40], rect_size: [800, 420], enable: countEnable });
canvas(`${F}/DuelCountdown`, false);
for (const stale of ["Glow", "Digit"]) if (b.find(`${F}/DuelCountdown/${stale}`)) b.remove(`${F}/DuelCountdown/${stale}`);
emboss(`${F}/DuelCountdown/Number`, { pos: [0, 30], size: [360, 300], fs: 240, depth: 12 });
label(`${F}/DuelCountdown/Sub`, { pos: [0, -170], size: [800, 60], fs: 32, color: "#FFFFFF", outline: 4 });
["Number", "Sub"].forEach((name, index) => b.patch(`${F}/DuelCountdown/${name}`, { display_order: index }));

// Round banner: "Round N!" lands big at the top middle of the board before each game of a best of three, then
// flies up and fades (LeagueDuelBoardUILogic animates scale, position and alpha).
const bannerEnable = b.find(`${F}/DuelRoundBanner`) ? b.find(`${F}/DuelRoundBanner`).jsonString.enable : false;
b.empty(`${F}/DuelRoundBanner`, { anchor: "middle-center", pos: [0, 290], rect_size: [1000, 220], enable: bannerEnable });
canvas(`${F}/DuelRoundBanner`, false);
emboss(`${F}/DuelRoundBanner/Text`, { pos: [0, 0], size: [1000, 220], fs: 160, depth: 9 });

// Fog over the opponent half (cells x 35..516, y -250..250 plus the actors standing on them). Five soft banks
// overlap; LeagueDuelBoardUILogic drifts them gently, then slides them apart and fades them out on the start.
const fogEnable = b.find(`${F}/DuelFog`) ? b.find(`${F}/DuelFog`).jsonString.enable : false;
b.empty(`${F}/DuelFog`, { anchor: "middle-center", pos: [470, 0], rect_size: [1100, 1080], enable: fogEnable });
canvas(`${F}/DuelFog`, false);
// The whole right half: from the board's centre line to past the right edge and from top to bottom (2026-10-24).
// Decoration only, so it may sit under the PC top-right buttons and spill off the canvas (L012/L013 warnings).
const fogLayers = [
  ["Back", FOG_BANK, [-90, 0], [1180, 1120], false, 1],
  ["Upper", FOG_DRIFT, [-70, 360], [1200, 560], true, 0.95],
  ["Lower", FOG_DRIFT, [-40, -360], [1200, 560], false, 0.95],
  ["Right", FOG_BANK, [400, 0], [800, 1150], true, 0.95],
  ["Front", FOG_BANK, [-30, 0], [1100, 760], true, 0.9],
];
for (const [name, ruid, pos, size, flip, alpha] of fogLayers) {
  b.sprite(`${F}/DuelFog/${name}`, { anchor: "middle-center", pos, rect_size: size, image_ruid: ruid, color: "#E4ECF6", alpha,
    sprite_type: 0, raycast: false });
  b.patchComponent(`${F}/DuelFog/${name}`, S, { Type: 0, PreserveSprite: 0, FlipX: flip, RaycastTarget: false,
    Color: rgba(0.894, 0.925, 0.965, alpha) });
}
fogLayers.forEach(([name], index) => b.patch(`${F}/DuelFog/${name}`, { display_order: index }));

// The strip and the countdown draw above the board actors (the fog right over them); the start/retreat buttons
// stay on top of the strip.
const order = b.listEntities().filter(e => e.path.startsWith(`/ui/ExpeditionPresentationUI/${F}/`)
  && e.path.split("/").length === `/ui/ExpeditionPresentationUI/${F}`.split("/").length + 1).map(e => e.path.split("/").pop());
const front = ["DuelFog", "DuelHeader", "DuelHand", "DuelCountdown", "DuelRoundBanner", "StartBattleButton", "TowerRetreatButton"];
const rest = order.filter(name => !front.includes(name));
rest.concat(front).forEach((name, index) => b.patch(`${F}/${name}`, { display_order: index }));

b.write(FILE, { bind: { mlua: path.join(root, "RootDesk/MyDesk/League/UI/LeagueDuelBoardUILogic.mlua"),
  props: {
    Hand: H, CardScroll: `${H}/Cards`, EmptyText: `${H}/Empty`, CountText: `${H}/CountChip/Text`, HintText: `${H}/Hint`,
    Header: `${F}/DuelHeader`, HeaderTitle: `${F}/DuelHeader/Title`,
    Countdown: `${F}/DuelCountdown`, CountdownSub: `${F}/DuelCountdown/Sub`, CountdownWord: `${F}/DuelCountdown/Number`,
    CountdownNumber: `${F}/DuelCountdown/Number/Face`, CountdownShade: `${F}/DuelCountdown/Number/Shade`,
    RoundBanner: `${F}/DuelRoundBanner`, RoundBannerWord: `${F}/DuelRoundBanner/Text`,
    RoundBannerText: `${F}/DuelRoundBanner/Text/Face`, RoundBannerShade: `${F}/DuelRoundBanner/Text/Shade`,
    Fog: `${F}/DuelFog`,
    StartButton: `${F}/StartBattleButton`, RetreatButton: `${F}/TowerRetreatButton`,
  } } });
