"""Allocation-safe RAM rollback, replay lifetime and request-local fog projection."""
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tools/msw"))
from mlua_test_harness import create_harness
from tools.msw.balance.power_host import PowerHost


class RamSnapshotContract(unittest.TestCase):
    def test_restore_retains_captured_assignment_order(self):
        h=create_harness();h.load_class("MasterDataValueLogic")
        h.lua.execute("""
            local root={};for i=1,30 do root['key'..i]=i end
            local expected={};for key in pairs(root) do expected[#expected+1]=key end
            local writes={}
            setmetatable(root,{__newindex=function(t,key,value)
                writes[#writes+1]=key;rawset(t,key,value)
            end})
            local snapshot=_MasterDataValueLogic:CaptureTableState(root)
            _MasterDataValueLogic:RestoreTableState(snapshot)
            assert(#writes==#expected)
            for i,key in ipairs(expected) do assert(writes[i]==key) end
        """)

    def test_sparse_false_alias_cycle_and_opaque_values_restore_in_place(self):
        h=create_harness();h.load_class("MasterDataValueLogic")
        h.lua.execute("""
            local shared={amount=7,granted=false}
            local key={id='opaque'};local callback=function() return 9 end
            local root={a=shared,b=shared,[2]=false,[8]='sparse',callback=callback}
            root.self=root;root[key]='retained'
            local snapshot=_MasterDataValueLogic:CaptureTableState(root)
            root.a={};root.b=nil;root.self={};root[2]=true;root[8]=nil;root[3]='new'
            root.callback=nil;root[key]=nil;shared.amount=0;shared.granted=true;shared.new=true
            for pass=1,2 do
                _MasterDataValueLogic:RestoreTableState(snapshot)
                assert(root.a==shared and root.b==shared and root.self==root)
                assert(root[2]==false and root[8]=='sparse' and root[3]==nil)
                assert(root[key]=='retained' and root.callback==callback and callback()==9)
                assert(shared.amount==7 and shared.granted==false and shared.new==nil)
            end
        """)

    def test_nested_boundaries_keep_independent_restore_points(self):
        h=create_harness();h.load_class("MasterDataValueLogic")
        h.lua.execute("""
            local child={value=1};local root={child=child}
            local outer=_MasterDataValueLogic:CaptureTableState(root)
            child.value=2
            local inner=_MasterDataValueLogic:CaptureTableState(root)
            root.child={value=3};child.value=4
            _MasterDataValueLogic:RestoreTableState(inner)
            assert(root.child==child and child.value==2)
            _MasterDataValueLogic:RestoreTableState(outer)
            assert(root.child==child and child.value==1)
        """)


class ReplaySequenceIndexContract(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.h.load_class("CombatReplayDirectorLogic")
        self.h.lua.execute("""
            d=_CombatReplayDirectorLogic
            d.ReplayData={runId='R',bossInstanceId='B',combatId=5,streamMode='LIVE',
                cues={{sequence=1,type='SPAWN',tick=0}}}
            d.CombatStarted=false;d.StartupReady=true
            _GameAudioPresentationLogic={CombatPaused=false}
            function append(cues)
                return d:AppendReplayCues(_HttpService:JSONEncode({combatId=5,bossInstanceId='B',cues=cues}))
            end
        """)

    def test_duplicates_gaps_out_of_order_and_legacy_unsequenced_cues(self):
        self.h.lua.execute("""
            assert(append({{sequence=2,type='HP',tick=1},{sequence=2,type='HP',tick=1}}))
            assert(append({{sequence=5,type='HP',tick=5}}))
            assert(append({{sequence=3,type='HP',tick=3},{type='MP',tick=5}}))
            assert(append({{sequence=5,type='HP',tick=5},{sequence=6,type='HP',tick=6}}))
            assert(#d.ReplayData.cues==6)
            assert(d.ReplayData.cues[4].sequence==3 and d.ReplayData.cues[5].sequence==nil)
            assert(d._T.cueSequenceIndex.maxSequence==6)
            assert(append({{type='MP',tick=5}}) and #d.ReplayData.cues==7)
        """)

    def test_new_chunks_do_not_rescan_history(self):
        self.h.lua.execute("""
            local base=ipairs;local historyVisits=0
            ipairs=function(rows)
                local nextItem,state,key=base(rows)
                local history=rows==d.ReplayData.cues
                return function(s,k)
                    local i,v=nextItem(s,k)
                    if history and i~=nil then historyVisits=historyVisits+1 end
                    return i,v
                end,state,key
            end
            for n=2,201 do assert(append({{sequence=n,type='HP',tick=n}})) end
            ipairs=base
            assert(#d.ReplayData.cues==201 and historyVisits==1)
        """)

    def test_replaced_list_reopen_and_stop_do_not_retain_seen_sequences(self):
        self.h.lua.execute("""
            assert(append({{sequence=2,type='HP',tick=1}}))
            d.ReplayData.cues={{sequence=1,type='SPAWN',tick=0},{sequence=9,type='HP',tick=9}}
            assert(append({{sequence=2,type='HP',tick=1}}))
            assert(#d.ReplayData.cues==3 and d._T.cueSequenceIndex.maxSequence==9)
            d:StopReplay()
            assert(d._T.cueSequenceIndex==nil)
            d.ReplayData={combatId=5,bossInstanceId='B',cues={{sequence=1,type='SPAWN',tick=0}}}
            assert(append({{sequence=2,type='HP',tick=1}}) and #d.ReplayData.cues==2)
        """)

    def test_rejected_control_chunks_do_not_touch_cue_index_or_watchdog(self):
        self.h.lua.execute("""
            assert(append({{sequence=2,type='HP',tick=1}}))
            local index=d._T.cueSequenceIndex
            d.LiveIdleSeconds=7;d.WaitingForChunk=true
            d._T.pendingLiveSpeed={runId='R',bossInstanceId='B',combatId=5,requestSequence=8}
            assert(not d:AppendReplayCues(_HttpService:JSONEncode({combatId=6,cues={{sequence=3,type='END',tick=3}}})))
            assert(d:AppendReplayCues(_HttpService:JSONEncode({runId='R',bossInstanceId='B',combatId=5,
                speedControl=true,speedRequestSequence=8,speedAccepted=true})))
            assert(d._T.pendingLiveSpeed==nil and d._T.cueSequenceIndex==index)
            assert(d.LiveIdleSeconds==7 and d.WaitingForChunk and #d.ReplayData.cues==2)
            assert(d:AppendReplayCues(_HttpService:JSONEncode({combatId=5,bossInstanceId='B',
                terminal=true,cues={{sequence=3,type='END',tick=3}}})))
            assert(d.ReplayData.terminal and #d.ReplayData.cues==3)
        """)


class ProjectionKnowledgeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=PowerHost(ROOT,gates={},verify_each_snapshot=False)
        cls.h.lua.globals().makeBossData=cls.h.lua.execute(
            (ROOT/"tools/msw/fixtures/shared_boss_join_lifecycle.lua").read_text(encoding="utf-8"))

    def setUp(self):
        self.h.lua.execute("""
            data=makeBossData(5975);run=data.run.manual;party=run.parties.P01
            party.nodeId='F01';party.visited={schemaVersion=1,F01=true,F05=false}
            party.eventRevealedNodes={};party.discoveredNodeTypes={F01='START',F04='REST',F05='BOSS'}
            run.nodeStates={F01={uses=0},F04={uses=2},F05={uses=3}}
            q=_PlayerRunStateClientProjectionSupportLogic
        """)

    def tearDown(self):
        self.h.verify()
        self.assertEqual(self.h.adaptations,[])

    def test_full_response_builds_knowledge_once_without_leaking_neighbor_types(self):
        self.h.lua.execute("""
            local build=q.BuildClientVisitedNodeSet;local calls=0
            q.BuildClientVisitedNodeSet=function(self,p) calls=calls+1 return build(self,p) end
            local dto=q:ProjectClientManual(run)
            q.BuildClientVisitedNodeSet=build
            assert(calls==1)
            assert(dto.graph.nodeLayout.F02.nodeType=='UNKNOWN' and dto.graph.nodeLayout.F04==nil)
            assert(dto.parties.P01.discoveredNodeTypes.F05==nil and dto.nodeStates.F05==nil)
            assert(dto.nodeStates.F01 and party.visited.F05==false)
        """)

    def test_next_response_rebuilds_for_reveal_and_current_node_without_mutating_visits(self):
        self.h.lua.execute("""
            local first=q:ProjectClientManual(run)
            party.eventRevealedNodes.F04=true
            local revealed=q:ProjectClientManual(run)
            assert(first.graph.nodeLayout.F04==nil and revealed.graph.nodeLayout.F04.nodeType=='REST')
            assert(revealed.parties.P01.discoveredNodeTypes.F04=='REST' and revealed.nodeStates.F04)
            assert(revealed.graph.nodeLayout.F05.nodeType=='UNKNOWN' and revealed.nodeStates.F05==nil)
            party.eventRevealedNodes.F04=nil;party.nodeId='F05'
            local moved=q:ProjectClientManual(run)
            assert(moved.graph.nodeLayout.F05.nodeType=='BOSS' and moved.nodeStates.F05)
            assert(party.visited.F04==nil and party.visited.F05==false)
            assert(first.parties.P01.discoveredNodeTypes.F05==nil)
        """)

    def test_standalone_auto_party_projection_keeps_compatibility(self):
        self.h.lua.execute("""
            party.eventRevealedNodes.F04=true
            local single=q:ProjectClientPlayerParty(run,party)
            local full=q:ProjectClientManual(run).parties.P01
            assert(_HttpService:JSONEncode(single)==_HttpService:JSONEncode(full))
            assert(single.discoveredNodeTypes.F04=='REST' and single.discoveredNodeTypes.F05==nil)
            assert(q:ProjectClientPlayerParty(run,nil)==nil)
        """)


if __name__=="__main__":
    unittest.main(verbosity=2)
