"use strict";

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

module.exports = { SOURCE_ROOT, CORE_MODELS, SAMPLE_BY_SCREEN, coreModelPath, sampleModelPath };
