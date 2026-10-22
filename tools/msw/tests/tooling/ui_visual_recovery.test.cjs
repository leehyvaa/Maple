"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { readCsv } = require("../../builders/dataset_generation_support.cjs");
const ROOT = path.resolve(__dirname, "../../../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const B = "ScreenRoot/ActivityRoot/MiniGamePopup";
const quiet = console.log;
console.log = () => {};
try {
  const minigame = UIBuilder.read(path.join(ROOT, "ui/ManualExplorationUI.ui"));
  function requireVisuals(b) {
    // 053f0e8df/a79bfb339: the polygon cloak/hood/face/buckle and telegraph lanes were retired; the arrow-dodge
    // player is drawn by the native avatar (account representative look) under the same Player anchor.
    for (const type of ["MOD.Core.AvatarGUIRendererComponent", "MOD.Core.CostumeManagerComponent"]) {
      const component = b.getComponent(`${B}/ArrowPanel/Player/Avatar`, type);
      assert(component && component.Enable !== false, `Player/Avatar ${type}`);
    }
    assert.equal(b.find(`${B}/ArrowPanel/Player/Avatar`).jsonString.enable ?? true, true, "Player/Avatar visible");
    for (let i = 1; i <= 6; i++) for (const p of [`Telegraph${i}/Warning`, `Arrow${i}/Head`, `Arrow${i}/Fletch`]) {
      assert(b.find(`${B}/ArrowPanel/${p}`), p);
    }
    for (const p of ["SpikePanel/DragCursor/Halo", "SpikePanel/DragCursor/Core", "LockPanel/Track/Needle/Tip",
      "MiningPanel/Gauge/Needle/Head"]) {
      assert(b.find(`${B}/${p}`), p);
    }
    // c1fab19de: the polygon crystals became four ore break-stage sprites (patch_mining_ore_sprites.cjs).
    for (let stage = 1; stage <= 4; stage++) {
      const sprite = b.getComponent(`${B}/MiningPanel/OreArt/Stage${stage}`, "MOD.Core.SpriteGUIRendererComponent");
      assert(sprite && sprite.ImageRUID && sprite.ImageRUID.DataId, `MiningPanel/OreArt/Stage${stage}`);
    }
    const { CAPTIONS } = require("../../builders/patch_manual_exploration_entity_budget.cjs");
    for (const [p, key] of Object.entries(CAPTIONS)) {
      const label = b.getComponent(`${B}/${p}`, "MOD.Core.TextGUIRendererComponent");
      assert.equal(label.Text, `ui.minigame.visual.${key}`);
      assert.equal(label.IsLocalizationKey, true);
    }
    for (const [bg, fg] of [["ArrowPanel/Arena", "ArrowPanel/Player"], ["SpikePanel/Board", "SpikePanel/DragCursor"], ["HeaderPlate", "GameTitle"]]) {
      assert(b.find(`${B}/${bg}`).jsonString.displayOrder < b.find(`${B}/${fg}`).jsonString.displayOrder, `${bg} must stay behind ${fg}`);
    }
  }
  requireVisuals(minigame);
  const count = minigame.listEntities().length;
  require("../../builders/patch_exploration_minigames_ui.cjs").patchMinigames(minigame);
  require("../../builders/patch_manual_exploration_entity_budget.cjs").apply(minigame);
  assert.equal(minigame.listEntities().length, count, "rebuilding must not erase or duplicate restored art");
  requireVisuals(minigame);

  const shop = UIBuilder.read(path.join(ROOT, "ui/ShopUI.ui"));
  require("../../builders/patch_shop_entity_budget.cjs").apply(shop);
  for (const frame of Array.from({ length: 6 }, (_, i) => `ScreenRoot/Window/ProductCard${i + 1}/GradeFrame`)) {
    assert(!shop.find(frame),`${frame}: shop products must have no grade border`);
  }
  assert(!shop.find("ScreenRoot/ConfirmPopup/Panel/IconGradeSlot"),"confirmation is not an item grid");
  const home = UIBuilder.read(path.join(ROOT, "ui/HeadquartersUI.ui"));
  require("../../builders/patch_headquarters_entity_budget.cjs").apply(home);
  // be2fbb117: the minigame/skill demo buttons moved off the home screen into the Maker-only ShowcaseMenuUI.
  for (const p of ["AdminButton", "ObjectivesButton", "ContentRoot/HOME/LeagueStartButton"]) {
    assert(home.getComponent(`ScreenRoot/Window/${p}/ThemeIcon`, "MOD.Core.SpriteGUIRendererComponent").ImageRUID.DataId, p);
  }
  assert(home.find("ScreenRoot/Window/ShowcaseMenuButton"), "showcase menu entry replaces the demo buttons");
  const dispatch = UIBuilder.read(path.join(ROOT, "ui/ExpeditionDispatchUI.ui"));
  require("../../builders/patch_dispatch_entity_budget.cjs").apply(dispatch);
  for (let i = 1; i <= 6; i++) for (const suffix of ["Value", "Bar", "Bar/Fill"]) {
    assert(dispatch.find(`ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat${i}/${suffix}`));
  }

  const locale = new Map(readCsv(path.join(DATA, "LocaleAdventureData.csv")).rows.map(r => [r.Key, r]));
  const registered = new Set(readCsv(path.join(DATA, "ContentLocaleKeys.csv")).rows.map(r => r.localeKey));
  const required = {
    "ui.manual.journal.": "title latest supply turnsAgo injury action.abandon_run action.ambush action.ambush_defend action.arrival action.close_dungeon action.emergency_escape action.encounter_choice action.event action.mining action.monster action.monster_loss action.node_function_choice action.open_rest_ports action.remove_trace action.resolve_boss_tick action.rest action.rival action.rival_loss action.rout action.skip_node action.use_central_gate action.use_node action.wait health.exhausted health.healthy health.worn trace.multiple_parties trace.multiple_passages trace.old trace.recent trace.unknown",
    "ui.minigame.test.": "agi description_ARROW_DODGE description_LOCKPICK description_SPIKE_PATH failed grade_2 grade_3 grade_4 invalid loading passed required sense_bonus theme_RUINS threshold timeout",
    "ui.runhistory.": "001 002 003",
    "ui.minigame.visual.": Object.values(require("../../builders/patch_manual_exploration_entity_budget.cjs").CAPTIONS).join(" "),
  };
  let translated = 0;
  for (const [prefix, suffixes] of Object.entries(required)) for (const suffix of suffixes.split(" ")) {
    const key = prefix + suffix;
    assert(registered.has(key), key);
    for (const language of ["ko", "en"]) assert(locale.get(key)?.[language]?.trim(), `${key}:${language}`);
    translated++;
  }
  console.log = quiet;
  console.log(`PASS UI visual recovery: four builders, shop borders excluded, minigame regeneration/order, ${translated} bilingual keys`);
} finally { console.log = quiet; }
