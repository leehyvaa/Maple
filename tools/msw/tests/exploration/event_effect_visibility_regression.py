"""Execute authored event effects and fog projection against isolated run tables."""
import csv,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
class EventEffects(unittest.TestCase):
 def setUp(self):
  self.h=create_harness(); self.lua=self.h.lua
  for name,methods in {
   'DungeonEventLogic': {'RevealEventNode','RevealNearestElitePath','RevealNearby','RevealAll','ApplyCanonicalOperation','SupportApplyCanonicalResourceOp','SupportApplyCanonicalPartyEffectOp','SupportApplyCanonicalRevealOp','SupportApplyCanonicalEncounterOp'},
   'ExplorationResourceDeltaDomainLogic': None,
   'ExplorationRunQueryLogic': {'GetNodeForRun','GetEncounterForRun','GetRunNeighbors','BuildAvailableMoves','IsEdgeClosed'},
   'PlayerRunStateClientProjectionSupportLogic': {'ProjectClientDiscoveredNodeTypes','BuildClientVisitedNodeSet','BuildClientVisibleNodeSet','BuildClientGraphProjection','CopyClientSafe'},
   'HeadlessCombatUnitTargetLogic': {'BuildEventCombatStatuses'},
   'HeadlessCombatEffectLogic': {'TickStatuses'},
   'HeadlessCombatResultLogic': {'PushCue','IsEvidenceOnlyCue','IsPresentationOnlyCue'},
   'HeadlessCombatDamageResolutionLogic': {'GetTemporaryStatusValueBp'},
  }.items(): self.h.load_class(name,methods)
  self.lua.execute('''
   local getCombatInteger=_CombatRuntimeCatalogLogic.GetInteger
   _CombatRuntimeCatalogLogic.GetInteger=function(self,key) if key=="BASIS_POINTS" then return 10000 end return getCombatInteger(self,key) end
   _ExplorationRuleCatalogLogic.NormalizeTheme=function(_,s) return s=="volcano" and "LAVA" or s end
  ''')
 def test_reveal_and_timed_effects(self):
  self.lua.execute((ROOT/'tools/msw/fixtures/event_effect_visibility_cases.lua').read_text(encoding='utf-8'))
 def test_closed_path_and_no_elite(self):
  self.lua.execute('''
   local r={graph={adjacency={A={"B","C"},B={"A"},C={"A","D"},D={"C"}}},
    frozenNodeLayout={A={nodeType="EVENT"},B={nodeType="ELITE"},C={nodeType="EVENT"},D={nodeType="ELITE"}},
    environment={closedEdges={["A:B"]=true}}}
   r.graph.edgeOrder={{edgeId="A:B",fromNodeId="A",toNodeId="B"},{edgeId="A:C",fromNodeId="A",toNodeId="C"},{edgeId="C:D",fromNodeId="C",toNodeId="D"}}
   local p={}; assert(_DungeonEventLogic:RevealNearestElitePath(r,p,"A")=="D")
   assert(not p.eventRevealedNodes.B and p.eventRevealedNodes.C)
   r.environment.closedEdges["C:D"]=true
   local q={}; assert(_DungeonEventLogic:RevealNearestElitePath(r,q,"A")=="")
   assert(q.eventRevealedNodes==nil)
  ''')
 def test_authored_contract(self):
  p=ROOT/'RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv'
  with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
  seen=0
  for r in rows:
   for field in ('costJson','successJson','failureJson','majorFailureJson'):
    for op in json.loads(r[field] or '[]'):
     self.assertNotIn(op['op'],['NEXT_COMBAT_START_STATUS','NEXT_ELITE_DROP_RATE','IGNORE_POST_COMBAT_SUPPLY_COST'])
     if op['op'] in ('RUN_MODIFIER','TIMED_COMBAT_STATUS','ELITE_DROP_RATE','ENVIRONMENT_DAMAGE_IMMUNITY','GRANT_FARM_PROFILE_RATE'):
      self.assertEqual(op['duration_ticks'],50);seen+=1
   if r['choiceId']=='evt_air_pocket__maintain':self.assertEqual(json.loads(r['successJson']),[{'op':'SUPPLY_FLAT','value':50}])
  self.assertEqual(seen,6)
if __name__=='__main__':unittest.main(verbosity=2)
