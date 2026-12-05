#!/usr/bin/env node
// Syncs the in-dungeon UI skin (Assets/UI/DungeonSkin) into runtime data:
//   1. PresentationAssetData/VariantData rows for every uploaded part (UI.DUNGEON_SKIN.*)
//   2. DungeonUISkinCatalogLogic.mlua: per-theme palette, role metadata and UI role bindings
// Usage: node tools/msw/builders/generate_dungeon_ui_skin.cjs --check | --publish | --dry-run
"use strict";

const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { readCsv, serializeCsv, existingTextFormat, parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const MODE = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: path.join(ROOT, "RootDesk/MyDesk") });
const OUTPUTS = new Map();
const SKIN_DIR = path.join(ROOT, "Assets/UI/DungeonSkin");
const ASSET_CSV = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv");
const VARIANT_CSV = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetVariantData.csv");
const CATALOG_MLUA = path.join(ROOT, "RootDesk/MyDesk/Shared/UIShell/Screen/DungeonUISkinCatalogLogic.mlua");
const THEME_ORDER = ["forest", "snow", "ruins", "lava", "canyon"];

// Role bindings: entity path -> sprite role (s), text role (t) and optional sibling order (z: back|front).
// Sprite roles resolve to UI.DUNGEON_SKIN.<THEME>.<ROLE> (themed) or UI.DUNGEON_SKIN.<ROLE> (generic);
// FILL_* roles only recolor the existing sprite from the theme palette; CLEAR hides the sprite.
const MANUAL = "/ui/ManualExplorationUI/ScreenRoot/Window";
const PARTY = "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot";
const ENCOUNTER = "/ui/ManualExplorationUI/ScreenRoot/EncounterRoot/Window";
const BINDINGS = [
  [`${MANUAL}`, "FILL_PAGE"],
  [`${MANUAL}/LargeScreenSurface`, "FILL_PAGE"],
  [`${MANUAL}/MapPanel`, "FILL_OUTLINE"],
  [`${MANUAL}/MapPanel/SkinFrame`, "WINDOW"],
  [`${MANUAL}/AbandonButton`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/RuleCodexButton`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/CombatDefeatNotice`, "PANEL"],
  [`${MANUAL}/CombatDefeatNotice/Text`, null, "TEXT"],
  [`${MANUAL}/TraceTooltip`, "PANEL"],
  [`${MANUAL}/TraceTooltip/Content/Text`, null, "TEXT"],
  [`${MANUAL}/CommandPanel/Action1Button`, "BTN_PRIMARY", "TEXT_ON_PRIMARY"],
  [`${MANUAL}/CommandPanel/Action2Button`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/CommandPanel/Action1CooldownText`, null, "TEXT_SUB"],
  [`${MANUAL}/CommandPanel/Action2CooldownText`, null, "TEXT_SUB"],
  // Tactical menu (전술행동) row authored by patch_tactical_menu_ui.cjs.
  [`${MANUAL}/CommandPanel/TacticalAmbushBtn`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/CommandPanel/TacticalReconBtn`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  // Automatic trace-erasing move toggle right of the supply bar (patch_manual_erase_trace_ui.cjs, 2026-10-25).
  [`${MANUAL}/HeaderStatus/EraseTraceToggle`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  // 보급하기 and the map landmark toggle panel, authored by patch_manual_map_landmarks_ui.cjs.
  [`${MANUAL}/CommandPanel/TacticalSupplyBtn`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/MapPanel/LandmarkToggles`, "PANEL"],
  [`${MANUAL}/CommandPanel/EscapeButton`, "BTN_PRIMARY", "TEXT_ON_PRIMARY"],
  [`${MANUAL}/CommandPanel/TakeoverButton`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/CommandPanel/InventoryButton`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  [`${MANUAL}/CommandPanel/StatusGroup`, "PANEL", null, "back"],
  [`${MANUAL}/CommandPanel/StatusText`, null, "TEXT"],
  [`${MANUAL}/CommandPanel/RivalSummaryText`, null, "TEXT_SUB"],
  [`${MANUAL}/HeaderStatus/ClosureChip`, "CHIP"],
  [`${MANUAL}/HeaderStatus/ClosureChip/Value`, null, "TEXT"],
  // The party HUD reparents the mobility chip into its rail during exploration, so it carries an alternate path (a).
  [`${MANUAL}/HeaderStatus/MobilityChip`, "CHIP", null, null, `${PARTY}/MobilityChip`],
  [`${MANUAL}/HeaderStatus/MobilityChip/Value`, null, "TEXT", null, `${PARTY}/MobilityChip/Value`],
  // Magnifier sense chip (patch_manual_sense_chip_ui.cjs) rides inside the mobility chip, so it shares the alternate path.
  [`${MANUAL}/HeaderStatus/MobilityChip/SenseChip`, "CHIP", null, null, `${PARTY}/MobilityChip/SenseChip`],
  [`${MANUAL}/HeaderStatus/MobilityChip/SenseChip/Value`, null, "TEXT", null, `${PARTY}/MobilityChip/SenseChip/Value`],
  [`${MANUAL}/HeaderStatus/PortStatusBadge`, null, "TEXT_GOLD"],
  // The food gauge Track/Fill keep their authored solid strip: the TRACK/BAR_FOOD pill art tapered at both ends.
  [`${MANUAL}/HeaderStatus/SupplyChip/Value`, null, "TEXT"],
  [`${MANUAL}/InventoryRoot`, "PANEL"],
  [`${MANUAL}/InventoryRoot/Title`, null, "TEXT_GOLD"],
  [`${MANUAL}/InventoryRoot/DetailText`, null, "TEXT"],
  [`${MANUAL}/InventoryRoot/DragHint`, null, "TEXT_SUB"],
  [`${MANUAL}/InventoryRoot/EscapeHint`, null, "TEXT_SUB"],
  [`${MANUAL}/InventoryRoot/ItemTemplate`, "SLOT"],
  [`${MANUAL}/InventoryRoot/ItemTemplate/Inset`, "CLEAR"],
  [`${MANUAL}/InventoryRoot/ItemTemplate/Quantity`, null, "TEXT"],
  [`${MANUAL}/InventoryRoot/Trash`, "BTN_SECONDARY"],
  [`${MANUAL}/InventoryRoot/Trash/Label`, null, "TEXT_ON_SECONDARY"],
  // Bag sort button authored by patch_manual_bag_sort_button.cjs.
  [`${MANUAL}/InventoryRoot/SortButton`, "BTN_SECONDARY"],
  [`${MANUAL}/InventoryRoot/SortButton/Label`, null, "TEXT_ON_SECONDARY"],
  [`${MANUAL}/Journal`, "PANEL"],
  [`${MANUAL}/Journal/Title`, null, "TEXT_GOLD"],
  [`${MANUAL}/Journal/RowTemplate`, null, "TEXT"],
  [`${MANUAL}/Journal/Latest`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  // Rival-squad encounter: the retired wood popup takes the dungeon panel; attack/cooperate/retreat map to danger/primary/secondary.
  [`${ENCOUNTER}`, "PANEL"],
  [`${ENCOUNTER}/Title`, null, "TEXT_GOLD"],
  [`${ENCOUNTER}/Body`, null, "TEXT"],
  [`${ENCOUNTER}/AttackButton`, "BTN_DANGER", "TEXT_ON_DANGER"],
  [`${ENCOUNTER}/CooperateButton`, "BTN_PRIMARY", "TEXT_ON_PRIMARY"],
  [`${ENCOUNTER}/RetreatButton`, "BTN_SECONDARY", "TEXT_ON_SECONDARY"],
  // Party rail: the root sprite is only enabled on the exploration map; member cards are skinned by
  // PartyStatusHudUILogic.ApplyCardSkin because combat replay keeps them transparent.
  [`${PARTY}`, "PANEL"],
  ...[1, 2, 3].flatMap((i) => [
    [`${PARTY}/Member${i}/Name`, null, "TEXT"],
    [`${PARTY}/Member${i}/HPBar/Text`, null, "TEXT"],
  ]),
];

// Text roles: [fill palette key, outline palette key].
const TEXT_ROLES = {
  TEXT: ["text", "outline"],
  TEXT_SUB: ["textSub", "outline"],
  TEXT_GOLD: ["textGold", "outline"],
  TEXT_ON_PRIMARY: ["white", "primaryInk"],
  TEXT_ON_SECONDARY: ["text", "secondaryInk"],
  TEXT_ON_DANGER: ["white", "dangerInk"],
};
const FILL_ROLES = { FILL_PAGE: "pageBg", FILL_OUTLINE: "outline" };

function upsertRows(table, keyName, rows) {
  const byKey = new Map(table.rows.map((row, index) => [row[keyName], index]));
  let added = 0;
  let changed = 0;
  for (const row of rows) {
    const index = byKey.get(row[keyName]);
    if (index === undefined) {
      table.rows.push(row);
      added += 1;
    } else if (JSON.stringify(table.rows[index]) !== JSON.stringify({ ...table.rows[index], ...row })) {
      table.rows[index] = { ...table.rows[index], ...row };
      changed += 1;
    }
  }
  return { added, changed };
}

function writeCsv(file, table) {
  const format = existingTextFormat(file);
  OUTPUTS.set(path.relative(path.join(ROOT, "RootDesk/MyDesk"), file), serializeCsv(table.headers, table.rows, format));
}

function luaJson(value) {
  const json = JSON.stringify(value);
  if (json.includes("]==]")) throw new Error("JSON payload contains the long-bracket terminator");
  return `_HttpService:JSONDecode([==[${json}]==])`;
}

async function main() {
  const manifest = JSON.parse(fs.readFileSync(path.join(SKIN_DIR, "manifest.json"), "utf8"));
  const { THEMES } = await import(pathToFileURL(path.join(SKIN_DIR, "parts.mjs")).href);
  const uploaded = manifest.assets.filter((asset) => asset.ruid);

  const assetTable = readCsv(ASSET_CSV);
  const variantTable = readCsv(VARIANT_CSV);
  const assetResult = upsertRows(assetTable, "assetKey", uploaded.map((asset) => ({
    assetKey: asset.key, category: "UI", ownerId: "dungeon_skin",
    slot: asset.theme === "GENERIC" ? asset.role : `${asset.theme}.${asset.role}`,
    displayName: `던전 UI 스킨 ${asset.theme} ${asset.role}`, resourceType: "sprite", ruid: asset.ruid,
    rendererUsage: "IMAGE_RUID", sourcePackId: "", replaceScope: "MANUAL_EXPLORATION",
    "#note": `Assets/UI/DungeonSkin/${asset.file}; ${asset.imageType}${asset.border ? ` border L${asset.border.left} R${asset.border.right} T${asset.border.top} B${asset.border.bottom}` : ""}`,
  })));
  const variantResult = upsertRows(variantTable, "logicalAssetKey", uploaded.map((asset) => ({
    logicalAssetKey: asset.key, assetType: "sprite", pcRuid: asset.ruid, mobileRuid: asset.ruid,
    preloadGroup: "EXPEDITION_UI", fallbackKey: "", enabled: "true",
  })));
  writeCsv(ASSET_CSV, assetTable);
  writeCsv(VARIANT_CSV, variantTable);

  // A theme is usable only when every themed role is uploaded; otherwise the runtime falls back to FOREST.
  const themedRoles = [...new Set(manifest.assets.filter((a) => a.theme !== "GENERIC").map((a) => a.role))];
  const roles = {};
  for (const asset of manifest.assets) {
    roles[asset.role] = { generic: asset.theme === "GENERIC", type: asset.imageType };
  }
  const readyThemes = [];
  const palettes = {};
  for (const id of THEME_ORDER) {
    const t = THEMES[id];
    const done = themedRoles.every((role) => uploaded.some((a) => a.theme === t.themeId && a.role === role));
    if (done) readyThemes.push(t.themeId);
    palettes[t.themeId] = {
      pageBg: t.pageBg, outline: t.outline, text: t.text, textSub: t.textSub, textGold: t.textGold,
      textDim: t.textDim, primaryInk: t.primaryInk, secondaryInk: t.secondaryInk, dangerInk: t.dangerInk,
      white: "#ffffff", foodLow: t.danger[0],
    };
  }
  const genericReady = manifest.assets.filter((a) => a.theme === "GENERIC").every((a) => a.ruid);
  const bindings = BINDINGS.map(([p, s, t, z, a]) => ({ p, ...(s ? { s } : {}), ...(t ? { t } : {}), ...(z ? { z } : {}), ...(a ? { a } : {}) }));

  const source = `@Logic
script DungeonUISkinCatalogLogic extends Logic
	@ExecSpace("ClientOnly")
	method table GetReadyThemes()
		-- Generated by tools/msw/builders/generate_dungeon_ui_skin.cjs; themes whose every part is uploaded to D3vBO.
		return ${luaJson(readyThemes)}
	end
	@ExecSpace("ClientOnly")
	method boolean IsGenericReady()
		-- Generated: true once the shared (theme-independent) parts are uploaded.
		return ${genericReady ? "true" : "false"}
	end
	@ExecSpace("ClientOnly")
	method table GetPalettes()
		-- Generated from Assets/UI/DungeonSkin/parts.mjs THEMES; hex colors keyed by theme then palette key.
		return ${luaJson(palettes)}
	end
	@ExecSpace("ClientOnly")
	method table GetRoles()
		-- Generated from Assets/UI/DungeonSkin/manifest.json; generic roles have no theme segment in their asset key.
		return ${luaJson(roles)}
	end
	@ExecSpace("ClientOnly")
	method table GetTextRoles()
		-- Generated: text role -> {fill palette key, outline palette key}.
		return ${luaJson(TEXT_ROLES)}
	end
	@ExecSpace("ClientOnly")
	method table GetFillRoles()
		-- Generated: sprite roles that only recolor the authored sprite from the palette.
		return ${luaJson(FILL_ROLES)}
	end
	@ExecSpace("ClientOnly")
	method table GetBindings()
		-- Generated: entity path -> sprite role (s) and text role (t).
		return ${luaJson(bindings)}
	end
end
`;
  OUTPUTS.set(path.relative(path.join(ROOT, "RootDesk/MyDesk"), CATALOG_MLUA), source);
  const result = finalizeOutputs({ liveDir: path.join(ROOT, "RootDesk/MyDesk"), outputs: OUTPUTS,
    mode: MODE, label: "dungeon-ui-skin" });
  console.log(JSON.stringify(result));
  console.log(`dungeon skin: assets +${assetResult.added}/~${assetResult.changed}, variants +${variantResult.added}/~${variantResult.changed}, ready=${readyThemes.join(",") || "-"}, generic=${genericReady}, bindings=${bindings.length}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
