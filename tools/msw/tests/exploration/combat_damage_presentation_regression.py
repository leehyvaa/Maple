"""Actual cue admission and damage presentation classification; no native UI emulation."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class DamagePresentationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("HeadlessCombatResultLogic", {
            "ResetCueBudget", "PushCue", "IsEvidenceOnlyCue", "IsPresentationOnlyCue"})
        self.h.load_class("DamageNumberPresenterLogic", {"ResolveOutcome"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            rules = {row["ruleId"]: int(row["integerValue"]) for row in csv.DictReader(stream)
                     if row["valueType"] == "INTEGER"}
        self.lua.globals()._CombatRuntimeCatalogLogic = self.lua.table_from({
            "GetInteger": lambda _, key: rules[key]})
        self.lua.execute("_HeadlessCombatResultLogic:ResetCueBudget(); cues={}")

    def test_debug_disabled_still_emits_minimal_outcomes(self):
        self.lua.execute("""
            assert(_CombatRuntimeCatalogLogic:GetInteger('EMIT_EVIDENCE_CUES') == 0)
            for _, kind in ipairs({'STATE','ATTACK_BOX','MISS','IFRAME_BLOCK'}) do
                _HeadlessCombatResultLogic:PushCue(cues,
                    {type=kind,tick=5,sourceId='a',targetId='b'})
            end
            assert(#cues==2 and cues[1].type=='MISS' and cues[2].type=='IFRAME_BLOCK')
            for _, cue in ipairs(cues) do
                local fields=0; for _ in pairs(cue) do fields=fields+1 end
                assert(fields==4)
            end
            assert(_HeadlessCombatResultLogic.DroppedCueCount==0)
            assert(_HeadlessCombatResultLogic.DegradedCueCount==0)
        """)

    def test_outcomes_yield_reserved_tail_to_authoritative_events(self):
        self.lua.execute("""
            local boundary=_CombatRuntimeCatalogLogic:GetInteger('MAX_CUES')
                -_CombatRuntimeCatalogLogic:GetInteger('CUE_CRITICAL_RESERVE')
            for i=1,boundary do table.insert(cues,{type='MOVE_TO'}) end
            for _, kind in ipairs({'MISS','IFRAME_BLOCK'}) do
                _HeadlessCombatResultLogic:PushCue(cues,{type=kind,tick=5})
            end
            assert(#cues==boundary and _HeadlessCombatResultLogic.DegradedCueCount==2)
            for _, kind in ipairs({'DAMAGE','DEATH','END'}) do
                _HeadlessCombatResultLogic:PushCue(cues,{type=kind,tick=5})
            end
            assert(#cues==boundary+3 and cues[#cues].type=='END')
            assert(_HeadlessCombatResultLogic.DroppedCueCount==0)
        """)

    def test_full_absorption_overrides_critical_but_partial_keeps_real_damage(self):
        self.lua.execute("""
            local presenter=_DamageNumberPresenterLogic
            assert(presenter:ResolveOutcome({type='DAMAGE',amount=123})=='NORMAL')
            assert(presenter:ResolveOutcome({type='DAMAGE',amount=123,critical=true})=='CRITICAL')
            assert(presenter:ResolveOutcome({type='MISS'})=='MISS')
            assert(presenter:ResolveOutcome({type='IFRAME_BLOCK'})=='BLOCK')
            assert(presenter:ResolveOutcome({type='DAMAGE',amount=0,absorbed=99,critical=true})=='BLOCK')
            assert(presenter:ResolveOutcome({type='DAMAGE',amount=43,absorbed=50})=='NORMAL')
            assert(presenter:ResolveOutcome({type='DAMAGE',amount=43,absorbed=50,critical=true})=='CRITICAL')
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
