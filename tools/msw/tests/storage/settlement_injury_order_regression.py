"""Resolved injury facts must survive storage representations without hash iteration differences."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/"tools/msw"))
from mlua_test_harness import create_harness
h=create_harness()
h.load_class("SettlementRewardPolicyLogic")
h.load_class("SettlementRewardSupportLogic")
h.lua.execute("""
 local rows={
   a={characterId='C1',severity='LIGHT',cause='MONSTER_DEFEAT'},
   z={characterId='C1',severity='HEAVY',cause='RIVAL_DEFEAT'},
   c={characterId='C2',severity='LIGHT',cause='MONSTER_DEFEAT'}}
 local first=nil
 for _,order in ipairs({{'a','z','c'},{'c','z','a'},{'z','a','c'}}) do
   local injuries={}
   for _,key in ipairs(order) do injuries[key]=copy(rows[key]) end
   local run={memberIds={'C1','C2'},manual={resolvedCombatInjuries=injuries}}
   local data={characters={{characterId='C1',injury={severity='NONE'}},{characterId='C2',injury={severity='NONE'}}}}
   local settlement={reportFacts={}}
   assert(_SettlementRewardSupportLogic:SupportApplyResolvedCombatInjuries(run,data,settlement)==3)
   assert(data.characters[1].injury.severity=='HEAVY' and data.characters[2].injury.severity=='LIGHT')
   local raw=_HttpService:JSONEncode(settlement.reportFacts)
   if first==nil then first=raw else assert(raw==first) end
   assert(_SettlementRewardSupportLogic:SupportApplyResolvedCombatInjuries(run,data,settlement)==0)
   assert(_HttpService:JSONEncode(settlement.reportFacts)==first)
 end
""")
print("PASS: stable injury facts, severity and exactly-once application for three insertion orders")

