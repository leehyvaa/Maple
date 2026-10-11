"use strict";
// League lineup screen rebuild (2026-10-11). "리그 출전 편성" keeps only its title bar and outer window; everything
// inside is the 탐험하기 member step copied from ui/ExpeditionDispatchUI through the project UI builder:
//   - ContentRoot takes the dispatch Content geometry (1460x640) and the window takes the dispatch size (1640x900),
//     so UISafeContentLayoutLogic fits both screens identically (LEAGUE_ENTRY profile width 1460).
//   - ContentRoot/MembersStep = dispatch MembersStep (Toolbar 추천 선택 / 프리셋 1-3 / 저장하기, SelectionText, the
//     five-column MemberScroll and its 178x206 card, SquadAnalysis). The unused SelectedDetailPanel, SelectionSlot1-3
//     and SquadPower are not copied.
//   - ContentRoot/Footer = dispatch Footer without its StatusText line, AutoExploreToggle as AutoProgressButton and
//     ConfirmMembersButton as StartButton at the right end; no [선택 초기화]. The 리그보상 link sits at the bottom left
//     and its card (lib/league_reward_card_ui.cjs) is Window/RewardPopup.
// Re-runnable: the copied subtrees are re-copied from the current dispatch file on every run, then bound to
// LeagueEntryUILogic. Usage: node tools/msw/builders/rebuild_league_entry_lineup.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { applyLeagueRewardCard } = require("./lib/league_reward_card_ui.cjs");

const EXT = String.fromCharCode(46) + "ui";
const SOURCE = path.join(root, "ui", "ExpeditionDispatchUI" + EXT);
const TARGET = path.join(root, "ui", "LeagueEntryUI" + EXT);
const MLUA = path.join(root, "RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua");
const SRC_WINDOW = "ScreenRoot/Window";
const SRC_CONTENT = `${SRC_WINDOW}/Content`;
const WINDOW = "ScreenRoot/Window";
const CONTENT = `${WINDOW}/ContentRoot`;
const X = "MOD.Core.UITransformComponent";
const SKIPPED_MEMBER_CHILDREN = new Set(["SelectedDetailPanel", "SelectionSlot1", "SelectionSlot2", "SelectionSlot3", "SquadPower"]);
const UUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
const REWARD_TEXT = /^\/ui\/LeagueEntryUI\/ScreenRoot\/Window\/(?:RewardPopup|ContentRoot\/Footer\/RewardLink)\//;

function rel(builder, entity) {
  return entity.path.slice(builder.root_path.length + 1);
}

function subtree(builder, relPath) {
  const full = `${builder.root_path}/${relPath}`;
  return builder.build().ContentProto.Entities.filter(e => e.path === full || e.path.startsWith(full + "/"));
}

function copyEntity(src, dst, entity, targetRel) {
  // Builder-level copy: components are deep-cloned into a new entity id under the target path.
  const js = entity.jsonString;
  const components = JSON.parse(JSON.stringify(js["@components"] || []));
  for (const component of components) {
    for (const [key, value] of Object.entries(component)) {
      if (typeof value === "string" && UUID.test(value)) {
        throw new Error(`copy would carry an entity reference ${entity.path}.${component["@type"]}.${key}`);
      }
    }
  }
  if (dst.find(targetRel)) dst.remove(targetRel);
  dst._add(targetRel, entity.componentNames, js.origin ? js.origin.entry_id : null, js.modelId, components,
    js.enable !== false);
  dst.patch(targetRel, { visible: js.visible !== false, localize: js.localize !== false, display_order: js.displayOrder });
}

function copySubtree(src, dst, sourceRel, targetRel, skip = () => false) {
  for (const entity of subtree(src, sourceRel)) {
    const own = rel(src, entity);
    const suffix = own.slice(sourceRel.length);
    if (skip(suffix)) continue;
    copyEntity(src, dst, entity, targetRel + suffix);
  }
}

function replaceComponents(src, dst, sourceRel, targetRel) {
  // Keeps the target entity id (bound by path elsewhere) but takes the source geometry and renderer.
  const source = src.find(sourceRel);
  for (const component of source.jsonString["@components"]) {
    const data = JSON.parse(JSON.stringify(component));
    delete data["@type"];
    dst.upsertComponent(targetRel, component["@type"], data);
  }
}

function rebuild(src, dst) {
  // 1. Outer window keeps its art; only its size matches the dispatch window so both screens scale alike.
  const srcWindow = src.getComponent(SRC_WINDOW, X);
  const window = dst.getComponent(WINDOW, X);
  // patch() rebuilds the transform; Maker loads the serialized scale, so both scale fields are restored.
  const kept = { UIScale: { ...window.UIScale } };
  if (window.Scale != null) kept.Scale = { ...window.Scale };
  dst.patch(WINDOW, { rect_size: [srcWindow.RectSize.x, srcWindow.RectSize.y] });
  dst.patchComponent(WINDOW, X, kept);
  // 2. Drop every legacy content child (InfoText, MyPanel, RivalPanel, ClearButton, StartButton, ...).
  for (const entity of dst.build().ContentProto.Entities) {
    const own = rel(dst, entity);
    if (own.startsWith(CONTENT + "/") && own.split("/").length === CONTENT.split("/").length + 1) dst.remove(own);
  }
  replaceComponents(src, dst, SRC_CONTENT, CONTENT);
  // 3. Member step, minus the hidden dispatch-only children.
  copySubtree(src, dst, `${SRC_CONTENT}/MembersStep`, `${CONTENT}/MembersStep`, suffix => {
    const first = suffix.split("/")[1];
    return first != null && SKIPPED_MEMBER_CHILDREN.has(first);
  });
  dst.patch(`${CONTENT}/MembersStep`, { enable: true });
  // 4. Footer: the two right-hand controls under their league names. The dispatch status line is not copied: the
  // league tier/round/theme line was dropped from the lineup footer (2026-10-12).
  copyEntity(src, dst, src.find(`${SRC_CONTENT}/Footer`), `${CONTENT}/Footer`);
  copySubtree(src, dst, `${SRC_CONTENT}/Footer/AutoExploreToggle`, `${CONTENT}/Footer/AutoProgressButton`);
  copySubtree(src, dst, `${SRC_CONTENT}/Footer/ConfirmMembersButton`, `${CONTENT}/Footer/StartButton`);
  dst.patch(`${CONTENT}/Footer/AutoProgressButton`, { enable: true });
  dst.patch(`${CONTENT}/Footer/StartButton`, { enable: true });
  // League copy keys replace the copied dispatch copy; localize_authored_ui then binds them (STATIC label, DYNAMIC rest).
  const T = "MOD.Core.TextGUIRendererComponent";
  dst.patchComponent(`${CONTENT}/Footer/AutoProgressButton/Label`, T, { Text: "ui.league.036" });
  dst.patchComponent(`${CONTENT}/Footer/StartButton`, T, { Text: "ui.league.007" });
  // 5. 리그보상 link (bottom left) and its hover card above the lineup.
  applyLeagueRewardCard(dst, { link: `${CONTENT}/Footer/RewardLink`, card: `${WINDOW}/RewardPopup` });
  dst.patchComponent(`${CONTENT}/Footer/RewardLink/Label`, T, { Text: "ui.league.reward.link" });
  dst.patchComponent(`${WINDOW}/RewardPopup/Header/Title`, T, { Text: "ui.league.reward.title" });
  dst.patchComponent(`${WINDOW}/RewardPopup/SeasonTitle`, T, { Text: "ui.league.reward.season_title" });
  dst.orderParentsBeforeChildren(CONTENT);
  return dst;
}

const BINDINGS = {
  SelectionText: `${CONTENT}/MembersStep/SelectionText`,
  Toolbar: `${CONTENT}/MembersStep/Toolbar`,
  SquadAnalysis: `${CONTENT}/MembersStep/SquadAnalysis`,
  StartButton: `${CONTENT}/Footer/StartButton`,
  AutoProgressButton: `${CONTENT}/Footer/AutoProgressButton`,
  RecommendButton: `${CONTENT}/MembersStep/Toolbar/RecommendButton`,
  EquipmentChangeButton: `${CONTENT}/MembersStep/SquadAnalysis/Equipment`,
};

function localizeLeagueEntry() {
  // localize_authored_ui.cjs restricted to this screen: the repo-wide pass also judges other screens' copy. Same
  // rules (catalog key -> STATIC key text, script-written -> DYNAMIC Korean text); only /ui/LeagueEntryUI rows of
  // LocalizedUIBindingData.csv are replaced, every other row is kept byte for byte.
  const fs = require("node:fs");
  const { loadLocaleCatalog } = require("../lib/locale_catalog.cjs");
  const { loadTextNodes, collectDynamicTextIds, isUserOwnedTextPath, INPUT_TYPES } = require("../lib/ui_localization_contract.cjs");
  const { readCsv } = require("./dataset_generation_support.cjs");
  const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  const bindingPath = path.join(dataDir, "LocalizedUIBindingData.csv");
  const catalog = loadLocaleCatalog(dataDir, { rootDir: root, strict: true });
  const { builders, nodes } = loadTextNodes(root);
  const { dynamic } = collectDynamicTextIds(root, nodes);
  const bindings = new Map(readCsv(bindingPath).rows.map(row => [`${row.uiPath}:${row.textField || "Text"}`, row]));
  const byKorean = new Map();
  for (const row of catalog.rows) if (!byKorean.has(row.ko)) byKorean.set(row.ko, row.Key);
  const inputPaths = new Set([...nodes.values()].filter(n => INPUT_TYPES.includes(n.type)).map(n => n.path));
  const prefix = "/ui/LeagueEntryUI/";
  const rows = [];
  const failures = [];
  const patches = [];
  for (const node of nodes.values()) {
    if (!node.path.startsWith(prefix)) continue;
    const binding = bindings.get(`${node.path}:${node.field}`);
    const original = node.component[node.field] || "";
    const inputValue = node.field === "Text" && inputPaths.has(node.path);
    // LeagueRewardTablePresenterLogic writes every reward link/card text at run time through relative child paths,
    // which the source scan cannot see, so they are DYNAMIC (later repo-wide passes keep a DYNAMIC row).
    const presenterOwned = node.field === "Text" && REWARD_TEXT.test(node.path);
    const mutable = inputValue || presenterOwned || (node.field === "Text" && dynamic.has(node.id))
      || binding?.textMode === "DYNAMIC";
    let key = binding?.localeKey || (catalog.byKey.has(original) ? original : "");
    if (!key && byKorean.has(original) && /[가-힣A-Za-z]/.test(original)) key = byKorean.get(original);
    const updates = {};
    if (key) {
      rows.push(`${node.path},${key},${mutable ? "DYNAMIC" : "STATIC"},${node.field}`);
      updates.IsLocalizationKey = !mutable;
      updates[node.field] = mutable ? catalog.byKey.get(key).ko : key;
      updates.AllowAutomaticTranslation = !inputValue && !(mutable && isUserOwnedTextPath(node.path));
    } else {
      updates.IsLocalizationKey = false;
      updates.AllowAutomaticTranslation = !inputValue && (mutable || /[가-힣A-Za-z]/.test(original))
        && !isUserOwnedTextPath(node.path);
      if (!mutable && /[가-힣]/.test(original)) failures.push(`Uncatalogued static copy ${node.path}: ${original}`);
    }
    if (Object.entries(updates).some(([name, value]) => node.component[name] !== value)) {
      patches.push([node.path, node.type, updates]);
    }
  }
  if (failures.length) throw new Error(failures.join("\n"));
  if (patches.length > 0) {
    // Applied through the project builder so its write policies run exactly as for the rebuild itself.
    const target = UIBuilder.read(TARGET);
    for (const [entityPath, type, updates] of patches) target.patchComponent(entityPath, type, updates);
    target.write(TARGET, { lint: true, strict: true });
  }
  rows.sort((a, b) => a.localeCompare(b, "en"));
  const raw = fs.readFileSync(bindingPath, "utf8");
  const nl = raw.includes("\r\n") ? "\r\n" : "\n";
  const lines = raw.split(nl);
  const first = lines.findIndex(line => line.startsWith(prefix));
  const kept = lines.filter(line => !line.startsWith(prefix));
  const at = first >= 0 ? first : kept.findIndex((line, index) => index > 0 && line.localeCompare(prefix, "en") > 0);
  kept.splice(at < 0 ? kept.length : at, 0, ...rows);
  fs.writeFileSync(bindingPath, kept.join(nl));
  return rows.length;
}

module.exports = { rebuild, BINDINGS };
if (require.main === module) {
  const src = UIBuilder.read(SOURCE);
  const dst = rebuild(src, UIBuilder.read(TARGET));
  dst.write(TARGET, { lint: true, strict: true, bind: { mlua: MLUA, props: BINDINGS } });
  const localized = localizeLeagueEntry();
  console.log(JSON.stringify({ output: "ui/LeagueEntryUI", source: "ui/ExpeditionDispatchUI", bound: Object.keys(BINDINGS),
    localizedBindings: localized }));
}
