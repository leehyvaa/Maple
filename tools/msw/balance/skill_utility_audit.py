"""Classify current canonical skill fields and check noncombat snapshot changes.

A low win contribution is never relabeled as utility. New, unclassified skill
parameters fail this audit; legacy compatibility definitions are not silently
treated as the 106 currently acquirable monster skills.
"""
import argparse
import hashlib
import json
from pathlib import Path

from .equipment_value_budget import COMBAT_OPS, UTILITY_OPS, STATS
from .power_balance_design import BalanceDesign
from .power_calibration_host import CalibrationHost

MONSTER_COMBAT_PARAMETERS=set("""chain coefficientBp cooldownSec damageType dotBp dotSec durationSec element
executeBp healBp healReductionBp hitBonusBp hits ignorePhysicalReductionBp intervalSec knockback movement
passive physicalOnly preferSealed primaryOnly secondaryBp shieldBp status statusBp statusSec support targets
thresholdBp valueBp storeRateBp storeCapBp curseBp curseSec chaseSec""".split())
UNIQUE_COMBAT_PARAMETERS=set("""healHpBp healMagicBp thresholdBp regenHpBp regenSec durationSec hpBonusBp hasteBp
auraBp lifestealBp overhealBp shieldCapBp radius targets reductionBp reflectBp storeBp storeCapBp
stanceReductionBp stanceCapBp comboHasteBp comboMax comboSec echoEvery echoBp cloneBp cooldownSec dotBp
stackMax spreadTargets spreadStacks explodeBp fieldBp fieldSec slowBp slowSec coldMax coldSec freezeSec
immuneSec shatterBp shatterTargets hitBp falloffBp chargeMax chargeSec dischargeBp linkTargets weakenBp
healReductionBp harvestMin harvestBp ambushBp pierceBp markBp markSec markCapBp refundBp pressureBp
pressureMax pressureDamageBp pullSec finishTargets echoCount echoDelaySec boostBp replayBp replayDelaySec openingMp""".split())


def classify_parameters(kind, parameters):
    allowed=MONSTER_COMBAT_PARAMETERS if kind=="slot" else UNIQUE_COMBAT_PARAMETERS if kind=="unique" else set()
    unknown=set(parameters)-allowed
    if unknown: raise ValueError("Skill parameters require explicit combat/utility valuation: "+repr(sorted(unknown)))
    return {key:"COMBAT_ONLY" for key in parameters}


def noncombat_delta(treatment,control):
    changes=[]
    for stat in STATS:
        a=(treatment.get("stats") or {}).get(stat,0); b=(control.get("stats") or {}).get(stat,0)
        if a!=b: changes.append({"kind":"MIXED_STAT","field":stat,"delta":a-b})
    for op,bucket in (treatment.get("explorationModifiers") or {}).items():
        if bucket==(control.get("explorationModifiers") or {}).get(op): continue
        if op not in COMBAT_OPS: changes.append({"kind":"NONCOMBAT_OR_REVIEW","field":op,"value":bucket})
    for field in ("injuryResistBp",):
        if treatment.get(field,0)!=control.get(field,0):
            changes.append({"kind":"NONCOMBAT","field":field,"delta":treatment.get(field,0)-control.get(field,0)})
    for field in ("partyLuckCalcFlat",):
        a=(treatment.get("modifiers") or {}).get(field,0); b=(control.get("modifiers") or {}).get(field,0)
        if a!=b: changes.append({"kind":"NONCOMBAT","field":field,"delta":a-b})
    return changes


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[3])
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    host=CalibrationHost(args.root); design=BalanceDesign(host); records=[]
    for target in design.targets:
        if target["kind"]=="equipment": continue
        fields=classify_parameters(target["kind"],json.loads(target["row"]["parametersJson"]))
        projections=[]
        for style in ("physical","magic"):
            treatment,control=design.pair(target,style,20,"solo")
            projections+=noncombat_delta(treatment,control)
        records.append({"id":target["id"],"kind":target["kind"],"tier":target["tier"],
                        "classified_fields":fields,"noncombat_projection_changes":projections,
                        "noncombat_reservation_required":bool(projections),
                        "utility_fraction":None if projections else 0.})
    host.verify()
    payload={"scope":"CURRENT_CANONICAL_106_MONSTER_AND_50_EVOLVED_UNIQUE_SKILLS",
             "records":records,"counts":{kind:sum(r["kind"]==kind for r in records) for kind in ("slot","unique")},
             "requires_separate_utility_valuation":sum(r["noncombat_reservation_required"] for r in records),
             "combat_balanced":False,"maker_verified":False,
             "limits":["Snapshot audit plus explicit classification of current runtime parameter contracts; not a battle balance result.",
                       "Legacy SkillCatalogData compatibility effects are not claimed to be current acquirable content.",
                       "Healing, shields, combat movement, freezes and damage prevention remain combat value, not expedition credit."]}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in payload.items() if k not in ("records","limits")},ensure_ascii=False,indent=2))


if __name__=="__main__":main()
