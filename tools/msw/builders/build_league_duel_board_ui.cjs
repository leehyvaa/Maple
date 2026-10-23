"use strict";
// League duel placement board parts (2026-10-23), under ExpeditionPresentationUI PlacementBoardRoot/BoardFrame:
//   DuelHand      bottom card strip of every member (horizontal RecycleScrollView, drag to scroll). Its card is the
//                 league lineup card (LeagueEntryUI MemberScroll/ItemTemplate) copied and scaled to 0.82 so the
//                 strip fits under the bottom grid row; MemberSelectionPanelPresenterLogic paints it as on that screen.
//   DuelHeader    top line: match title and the placed count / hint.
//   DuelCountdown big 3-2-1 number with a sub line (opponent reveal / waiting for the result).
//   DuelRoundBanner "Round N!" before each game of a Diamond best of three.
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
// Authoring-time image for the countdown digit (COMBAT.DAMAGE_DIGIT.NORMAL.3); runtime sets the real digit.
const DIGIT_PLACEHOLDER = "14a9988993d445bd837d910badf098ad";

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

// Countdown: one big number straight over the board (no backdrop), a short sub line under it. The number is the
// embossed damage-skin digit sprite (runtime swaps ImageRUID and sizes it); Number is the text fallback used only
// while the digit sprites are still loading.
const countEnable = b.find(`${F}/DuelCountdown`) ? b.find(`${F}/DuelCountdown`).jsonString.enable : false;
b.empty(`${F}/DuelCountdown`, { anchor: "middle-center", pos: [0, 40], rect_size: [800, 420], enable: countEnable });
canvas(`${F}/DuelCountdown`, false);
if (b.find(`${F}/DuelCountdown/Glow`)) b.remove(`${F}/DuelCountdown/Glow`);
b.sprite(`${F}/DuelCountdown/Digit`, { anchor: "middle-center", pos: [0, 30], rect_size: [200, 260], image_ruid: DIGIT_PLACEHOLDER,
  color: "#FFFFFF", sprite_type: 0, raycast: false, enable: false });
b.patchComponent(`${F}/DuelCountdown/Digit`, S, { Type: 0, PreserveSprite: 0, Color: { r: 1, g: 1, b: 1, a: 1 }, RaycastTarget: false });
label(`${F}/DuelCountdown/Number`, { pos: [0, 30], size: [360, 300], fs: 240, color: "#FFB21E", outline: 8 });
b.patchComponent(`${F}/DuelCountdown/Number`, T, { OutlineColor: { r: 0.42, g: 0.17, b: 0.02, a: 1 } });
label(`${F}/DuelCountdown/Sub`, { pos: [0, -170], size: [800, 60], fs: 32, color: "#FFFFFF", outline: 4 });
["Digit", "Number", "Sub"].forEach((name, index) => b.patch(`${F}/DuelCountdown/${name}`, { display_order: index }));

// Round banner: "Round N!" lands big at the top middle of the board before each game of a best of three, then
// flies up and fades (LeagueDuelBoardUILogic animates scale, position and alpha).
const bannerEnable = b.find(`${F}/DuelRoundBanner`) ? b.find(`${F}/DuelRoundBanner`).jsonString.enable : false;
b.empty(`${F}/DuelRoundBanner`, { anchor: "middle-center", pos: [0, 290], rect_size: [1000, 220], enable: bannerEnable });
canvas(`${F}/DuelRoundBanner`, false);
label(`${F}/DuelRoundBanner/Text`, { pos: [0, 0], size: [1000, 220], fs: 160, color: "#FFE080", outline: 9 });

// The strip and the countdown draw above the board actors; the start/retreat buttons stay on top of the strip.
const order = b.listEntities().filter(e => e.path.startsWith(`/ui/ExpeditionPresentationUI/${F}/`)
  && e.path.split("/").length === `/ui/ExpeditionPresentationUI/${F}`.split("/").length + 1).map(e => e.path.split("/").pop());
const front = ["DuelHeader", "DuelHand", "DuelCountdown", "DuelRoundBanner", "StartBattleButton", "TowerRetreatButton"];
const rest = order.filter(name => !front.includes(name));
rest.concat(front).forEach((name, index) => b.patch(`${F}/${name}`, { display_order: index }));

b.write(FILE, { bind: { mlua: path.join(root, "RootDesk/MyDesk/League/UI/LeagueDuelBoardUILogic.mlua"),
  props: {
    Hand: H, CardScroll: `${H}/Cards`, EmptyText: `${H}/Empty`, CountText: `${H}/CountChip/Text`, HintText: `${H}/Hint`,
    Header: `${F}/DuelHeader`, HeaderTitle: `${F}/DuelHeader/Title`,
    Countdown: `${F}/DuelCountdown`, CountdownNumber: `${F}/DuelCountdown/Number`, CountdownSub: `${F}/DuelCountdown/Sub`,
    CountdownDigit: `${F}/DuelCountdown/Digit`,
    RoundBanner: `${F}/DuelRoundBanner`, RoundBannerText: `${F}/DuelRoundBanner/Text`,
    StartButton: `${F}/StartBattleButton`, RetreatButton: `${F}/TowerRetreatButton`,
  } } });
