"use strict";

const { R, C, BUTTON_TRANSITIONS } = require("./dungeon_explorers_theme.cjs");
const { sampleStructureProfile } = require("./simplefantasy_catalog.cjs");
const { hexToRgba } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const LEGACY_RUID_MAP = Object.freeze({
  "6dfb3c78194a4136a7e239bc4841f003": R.dim,
  "25e9e123abed4ac9bf111dea6c5f8999": R.panel,
  "3608f79f8c9a44519c17ab112e723780": R.inner,
  "c24a8c38c85b4d7c81bfb317810a93e2": R.paper,
  "f01dc8f869404944b3366d2c854fe6f1": R.menu,
  "9bb8e4d004fb46bb9c1b528b3c1ebf9f": R.secondary,
  "e22dca176e7c48b39d5b40554b546e22": R.primary,
  "221e0dfba74e4526a42fdb5ef37f6167": R.close,
  "e4e080d5295f4685ab51c4a7ac17c923": R.primary,
});

function dataId(ref) {
  return ref && typeof ref === "object" ? ref.DataId : "";
}

function setDataId(ref, value) {
  if (ref && typeof ref === "object") ref.DataId = value;
}

function semanticRole(name) {
  if (/Close/i.test(name)) return "close";
  if (/Back/i.test(name)) return "back";
  if (/Cancel|Retire|Release|Delete/i.test(name)) return "danger";
  if (/Confirm|Start|Dispatch|Buy|Claim|Save|Apply|Accept/i.test(name)) return "primary";
  return "secondary";
}

function sampleProfile(screenName) { return sampleStructureProfile(screenName); }

function applySimpleFantasyTheme(builder, screenName = "") {
  let spriteCount = 0;
  let buttonCount = 0;
  let textCount = 0;
  const profile = sampleProfile(screenName);
  for (const entity of builder.entities) {
    const json = builder._entityJson(entity);
    const name = json.name || "";
    const sprite = builder.getComponent(json.path, "MOD.Core.SpriteGUIRendererComponent");
    const button = builder.getComponent(json.path, "MOD.Core.ButtonComponent");
    const text = builder.getComponent(json.path, "MOD.Core.TextGUIRendererComponent");
    if (sprite) {
      const mapped = LEGACY_RUID_MAP[dataId(sprite.ImageRUID)];
      if (mapped) {
        setDataId(sprite.ImageRUID, mapped);
        spriteCount += 1;
      }
      if (/^(Dim|Backdrop|Overlay)$/i.test(name)) setDataId(sprite.ImageRUID, R.dim);
      else if (/Tooltip/i.test(name)) setDataId(sprite.ImageRUID, R.tooltip);
      else if (/Progress.*Back|GaugeBack/i.test(name)) setDataId(sprite.ImageRUID, R.progressBack);
      else if (profile.usesAdventureHud && !button && /HP.*(Bar|Gauge)|Health/i.test(name)) {
        setDataId(sprite.ImageRUID, R.progressHP);
      } else if (profile.usesAdventureHud && !button && /Progress|Gauge|EXP/i.test(name)) {
        setDataId(sprite.ImageRUID, R.progressEXP);
      }
      else if (/Panel|Window|Frame/i.test(name) && !button) setDataId(sprite.ImageRUID, /Inner|Content|Detail/i.test(name) ? R.inner : R.panel);
    }
    if (button && sprite) {
      const role = semanticRole(name);
      const transition = BUTTON_TRANSITIONS[role] || BUTTON_TRANSITIONS.secondary;
      let normalRuid = transition.normal;
      if (profile.usesCharacterCards && /Character|Member|Roster/i.test(name)) normalRuid = R.characterSlot;
      else if (profile.usesShopCards && /Product|Mail|Message/i.test(name)) normalRuid = R.shopCard;
      else if (profile.usesRewardCards && /Reward|Pass|Result/i.test(name)) normalRuid = R.rewardSlot;
      setDataId(sprite.ImageRUID, normalRuid);
      const refs = button.ImageRUIDs || {};
      setDataId(refs.HighlightedSprite, normalRuid);
      setDataId(refs.PressedSprite, transition.pressed);
      setDataId(refs.SelectedSprite, normalRuid);
      setDataId(refs.DisabledSprite, R.disabled);
      buttonCount += 1;
    }
    if (text) {
      if (/Title|Header/i.test(name)) text.FontColor = hexToRgba(C.cream);
      else if (/Warning|Error|Danger/i.test(name)) text.FontColor = hexToRgba(C.danger);
      textCount += 1;
    }
  }
  return {
    spriteCount, buttonCount, textCount, samples: profile.samples,
    sampleStructures: profile.structures.map((structure) => ({
      name: structure.name, entityCount: structure.entityCount, sha256: structure.sha256,
    })),
  };
}

module.exports = { applySimpleFantasyTheme, sampleProfile, LEGACY_RUID_MAP };
