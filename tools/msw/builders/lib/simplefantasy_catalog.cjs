"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");

const SOURCE_ROOT = "C:/레퍼런스자료/패키지/ui-resource-simplefantasy-package/MyDesk/UIResourceSimpleFantasy";

const CORE_MODELS = Object.freeze([
  "Base", "BG", "Button", "Card", "ETC", "Icon",
  "Panel", "Slider", "Slot", "Tint", "Unit",
]);

const SAMPLE_BY_SCREEN = Object.freeze({
  HeadquartersUI: ["HUD_Lobby", "GameOption"],
  ExpeditionDispatchUI: ["AdventureEntrance", "ChallengeSelect", "CharacterInfo"],
  ExpeditionMaintenanceUI: ["Inventory", "CharacterInfo", "GearItemInfo", "SkillDetail", "ScrollItemUse", "PotentialReset", "PotentialSelect"],
  CharacterDetailUI: ["CharacterInfo"],
  ShopUI: ["Shop", "ShopPurchase"],
  MailboxUI: ["PostBox"],
  SeasonPassUI: ["SpecialPass"],
  SkillChoiceUI: ["SkillSelect", "SkillDetail"],
  RewardSummaryUI: ["Result", "StageResult"],
  ExpeditionPresentationUI: ["Result", "StageResult"],
  PartyStatusHudUI: ["HUD_Adventure"],
  ManualExplorationUI: ["HUD_Adventure"],
  AutoExplorationUI: ["AdventureEntrance", "Result"],
});

function coreModelPath(name) {
  if (!CORE_MODELS.includes(name)) throw new Error(`Unknown SimpleFantasy core model: ${name}`);
  return `${SOURCE_ROOT}/Core/UIR_SimpleFantasy_Core_${name}.model`;
}

function sampleModelPath(name) {
  return `${SOURCE_ROOT}/Sample/UIR_SimpleFantasy_Sample_${name}.model`;
}

const structureCache = new Map();

function loadSampleStructure(name) {
  if (structureCache.has(name)) return structureCache.get(name);
  const file = sampleModelPath(name);
  if (!fs.existsSync(file)) throw new Error(`Missing official SimpleFantasy sample: ${file}`);
  const raw = fs.readFileSync(file, "utf8");
  const document = JSON.parse(raw);
  const model = document?.ContentProto?.Json;
  if (model == null || !Array.isArray(model.Children)) {
    throw new Error(`Invalid official SimpleFantasy sample structure: ${file}`);
  }
  const entityNames = model.Children.map((child) => child.Name || "");
  const nameSet = new Set(entityNames);
  const hasName = (pattern) => entityNames.some((entityName) => pattern.test(entityName));
  const structure = Object.freeze({
    name,
    entityCount: model.Children.length,
    sha256: crypto.createHash("sha256").update(raw).digest("hex").toUpperCase(),
    rootName: model.Name,
    entityNames: Object.freeze(entityNames),
    hasEntity: (entityName) => nameSet.has(entityName),
    features: Object.freeze({
      characterCards: hasName(/CharacterInfo|AbilityInfo|Text_JobName|Layout_Character/i),
      shopCards: hasName(/Btn_Item_|Layout_MessageList|BG_PostPage|Text_ItemName/i),
      rewardCards: hasName(/Layout_Result|ClearScore|ClearTime|Reward/i),
      adventureHud: nameSet.has("Layout_StageProgress")
        && (nameSet.has("Layout_Gauge") || nameSet.has("Text_LeftTime")),
    }),
  });
  structureCache.set(name, structure);
  return structure;
}

function sampleStructureProfile(screenName) {
  const samples = SAMPLE_BY_SCREEN[screenName] || [];
  const structures = samples.map(loadSampleStructure);
  return {
    samples,
    structures,
    usesCharacterCards: structures.some((structure) => structure.features.characterCards),
    usesShopCards: structures.some((structure) => structure.features.shopCards),
    usesRewardCards: structures.some((structure) => structure.features.rewardCards),
    usesAdventureHud: structures.some((structure) => structure.features.adventureHud),
  };
}

module.exports = {
  SOURCE_ROOT, CORE_MODELS, SAMPLE_BY_SCREEN, coreModelPath, sampleModelPath,
  loadSampleStructure, sampleStructureProfile,
};
