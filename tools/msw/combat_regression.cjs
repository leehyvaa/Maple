#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const root = path.resolve(__dirname, "../..");
const effectLogicPath = path.join(root, "RootDesk/MyDesk/Combat/HeadlessCombatEffectLogic.mlua");
const effectLogic = fs.readFileSync(effectLogicPath, "utf8");

const BASIS_POINTS = 10000;
const DAMAGE_ELEMENT_WEAK_BP = 15000;
const DAMAGE_ELEMENT_SAME_BP = 5000;
const DAMAGE_ELEMENT_NEUTRAL_BP = 10000;

function clearScratch(scratch) {
  for (const key of Object.keys(scratch)) delete scratch[key];
}

function resolveDamageEffectScratch(scratch, effect, source) {
  clearScratch(scratch);
  for (const [key, value] of Object.entries(effect)) scratch[key] = value;
  if ((!scratch.element || scratch.element === "") && source.attackElement) {
    scratch.element = source.attackElement;
    scratch.elementShareBp = source.elementShareBp || 0;
  }
  return scratch;
}

function populateDamageDefenderScratch(scratch, target, temporaryReductionBp) {
  clearScratch(scratch);
  scratch.dodgeBp = target.dodgeBp;
  scratch.physicalReductionBp = (target.physicalReductionBp || 0) + temporaryReductionBp;
  scratch.magicReductionBp = (target.magicReductionBp || 0) + temporaryReductionBp;
  scratch.vulnerableBp = target.vulnerableBp;
  scratch.elementResistBp = target.elementResistBp;
  scratch.fireResistBp = target.fireResistBp;
  scratch.iceResistBp = target.iceResistBp;
  scratch.electricResistBp = target.electricResistBp;
  scratch.poisonResistBp = target.poisonResistBp;
  scratch.elementDefense = target.elementDefense;
  scratch.element = target.element;
  return scratch;
}

function mulBp(value, basisPoints) {
  if (value <= 0 || basisPoints <= 0) return 0;
  return Math.floor((value * basisPoints + 5000) / BASIS_POINTS);
}

function getElementBp(attackElement, defenseElement) {
  if (!attackElement || !defenseElement) return DAMAGE_ELEMENT_NEUTRAL_BP;
  if (attackElement === defenseElement) return DAMAGE_ELEMENT_SAME_BP;
  const advantage = (attackElement === "FIRE" && defenseElement === "NATURE")
    || (attackElement === "NATURE" && defenseElement === "WATER")
    || (attackElement === "WATER" && defenseElement === "FIRE")
    || (attackElement === "LIGHT" && defenseElement === "DARK")
    || (attackElement === "DARK" && defenseElement === "LIGHT");
  return advantage ? DAMAGE_ELEMENT_WEAK_BP : DAMAGE_ELEMENT_NEUTRAL_BP;
}

function applyElementResistance(amount, effect, defender) {
  const attackElement = effect.element || "";
  if (amount <= 0 || attackElement === "") return amount;
  const elementShareBp = Math.max(0, Math.min(BASIS_POINTS, effect.elementShareBp ?? BASIS_POINTS));
  if (elementShareBp <= 0) return amount;
  const neutralAmount = mulBp(amount, BASIS_POINTS - elementShareBp);
  let elementAmount = amount - neutralAmount;
  const defenseState = defender.elementDefense?.[attackElement] || "";
  if (defenseState === "IMMUNE") {
    elementAmount = Math.min(1, elementAmount);
  } else {
    let elementBp = getElementBp(attackElement, defender.element || "");
    if (defenseState === "HALF") elementBp = DAMAGE_ELEMENT_SAME_BP;
    else if (defenseState === "WEAK") elementBp = DAMAGE_ELEMENT_WEAK_BP;
    elementAmount = mulBp(elementAmount, elementBp);
  }
  if (defenseState === "IMMUNE") elementAmount = Math.max(1, elementAmount);
  return neutralAmount + elementAmount;
}

const failures = [];

if (!/method void ClearScratchTable\(table scratch\)/.test(effectLogic)) {
  failures.push("STATIC:ClearScratchTable missing");
}
if (!/defender\.elementDefense = target\.elementDefense/.test(effectLogic)) {
  failures.push("STATIC:elementDefense copy missing");
}
if (!/defender\.element = target\.element/.test(effectLogic)) {
  failures.push("STATIC:element copy missing");
}
if (!/self:ClearScratchTable\(result\)/.test(effectLogic)) {
  failures.push("STATIC:ResolveDamageEffect scratch reset missing");
}

const scratch = {};
resolveDamageEffectScratch(scratch, {
  kind: "DAMAGE",
  element: "FIRE",
  elementShareBp: BASIS_POINTS,
  coefficientBp: 12000,
  bonusStats: { str: 2 },
  hitBonusBp: 500,
}, { attackElement: "FIRE", attackElementShareBp: BASIS_POINTS });
resolveDamageEffectScratch(scratch, { kind: "DAMAGE", coefficientBp: BASIS_POINTS }, {});
if (scratch.element !== undefined && scratch.element !== "") {
  failures.push("REGRESSION:element bleed after neutral effect");
}
if (scratch.bonusStats !== undefined) {
  failures.push("REGRESSION:bonusStats bleed after neutral effect");
}
if (scratch.hitBonusBp !== undefined) {
  failures.push("REGRESSION:hitBonusBp bleed after neutral effect");
}

const target = {
  dodgeBp: 0,
  physicalReductionBp: 0,
  magicReductionBp: 0,
  vulnerableBp: BASIS_POINTS,
  elementResistBp: {},
  fireResistBp: 0,
  iceResistBp: 0,
  electricResistBp: 0,
  poisonResistBp: 0,
  element: "WATER",
  elementDefense: { FIRE: "WEAK" },
};
const preFixDefender = {
  dodgeBp: target.dodgeBp,
  physicalReductionBp: 2000,
  magicReductionBp: 2000,
  vulnerableBp: target.vulnerableBp,
  elementResistBp: target.elementResistBp,
  fireResistBp: target.fireResistBp,
  iceResistBp: target.iceResistBp,
  electricResistBp: target.electricResistBp,
  poisonResistBp: target.poisonResistBp,
  element: target.element,
};
const fixedDefender = {};
populateDamageDefenderScratch(fixedDefender, target, 2000);
const effect = { element: "FIRE", elementShareBp: BASIS_POINTS };
const preFixAmount = applyElementResistance(1000, effect, preFixDefender);
const fixedAmount = applyElementResistance(1000, effect, fixedDefender);
if (fixedAmount <= preFixAmount) {
  failures.push(`REGRESSION:elementDefense missing on temp-reduction scratch (${fixedAmount} <= ${preFixAmount})`);
}

const fixtureHash = crypto.createHash("sha256")
  .update(JSON.stringify({
    elementBleedCleared: scratch.element === undefined || scratch.element === "",
    preFixAmount,
    fixedAmount,
  }))
  .digest("hex");

const result = {
  ok: failures.length === 0,
  failures,
  fixtureHash,
  scenarios: {
    elementBleedCleared: scratch.element === undefined || scratch.element === "",
    preFixAmount,
    fixedAmount,
  },
};

const pinnedHash = "9ad9a3921dee781ba39ebb35fcc7afa8d0213ddb86b1893bd7cd30ce26206210";
if (!result.ok) {
  // keep failing exit path
} else if (fixtureHash !== pinnedHash) {
  failures.push(`REGRESSION:fixture hash drift expected=${pinnedHash} actual=${fixtureHash}`);
  result.ok = false;
} else {
  result.fixtureHashPinned = true;
}

console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;