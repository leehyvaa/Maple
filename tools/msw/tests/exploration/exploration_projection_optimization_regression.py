"""Real projection/publication methods; synthetic run and native JSON ports, not Maker."""
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
FIXTURES=ROOT/'tools/msw/fixtures'


def projection_harness():
    h=create_harness()
    h.load_class('MasterDataValueLogic',{'CopyValue','CopyJsonSafe'})
    h.load_class('ExplorationRunQueryLogic',{'GetNodeForRun','IsRandomNode','GetRandomNodeReveal'})
    h.load_class('PlayerRunStateClientProjectionSupportLogic',{'BuildClientGraphProjection','BuildClientGraphProjectionWithCache'})
    h.lua.execute((FIXTURES/'exploration_projection_inputs.lua').read_text(encoding='utf-8'))
    h.lua.execute('p=_PlayerRunStateClientProjectionSupportLogic;run=projectionInput();cache={}')
    return h


def graph_sequence(h, cached=True):
    h.lua.globals().useProjectionCache=cached
    h.lua.execute('''
        samples={}
        for _,step in ipairs(projectionChanges) do
            -- Command publication replaces RAM with a detached copy on every action.
            run=_MasterDataValueLogic:CopyValue(run)
            step[2](run)
            local party=run.parties.P01
            local result
            if useProjectionCache then result=p:BuildClientGraphProjectionWithCache(run,party,nil,cache)
            else result=p:BuildClientGraphProjection(run,party,nil) end
            samples[#samples+1]={name=step[1],payload=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(result))}
        end
    ''')
    return [{'name':row['name'],'graph':json.loads(row['payload'])} for _,row in h.lua.globals().samples.items()]


class GraphProjectionOptimization(unittest.TestCase):
    def test_failed_projection_does_not_publish_partial_cache_and_mutable_inputs_are_detached(self):
        h=projection_harness()
        h.lua.execute('''
            local known={N1=true,N4=true}
            local first=p:BuildClientGraphProjectionWithCache(run,run.parties.P01,known,cache).graph
            assert(first.nodeLayout.N4~=nil)
            local oldInput,oldTopology=cache.sourceGraph,cache.topology
            known.N4=nil
            assert(cache.visitedNodes.N4==true,'cache retained a mutable caller input')
            local query=_ExplorationRunQueryLogic.GetNodeForRun
            _ExplorationRunQueryLogic.GetNodeForRun=function() error('interrupted node projection') end
            local ok=pcall(function() p:BuildClientGraphProjectionWithCache(run,run.parties.P01,known,cache) end)
            assert(not ok and cache.graph==first and cache.sourceGraph==oldInput and cache.topology==oldTopology)
            _ExplorationRunQueryLogic.GetNodeForRun=query
            local retry=p:BuildClientGraphProjectionWithCache(run,run.parties.P01,known,cache).graph
            assert(retry~=first and retry.nodeLayout.N4==nil and first.nodeLayout.N4~=nil)
            assert(#retry.nodeOrder==2 and #first.nodeOrder==5)
        ''')

    def test_changed_and_unchanged_graphs_match_pre_optimization_outputs(self):
        expected=json.loads((FIXTURES/'exploration_projection_golden.json').read_text(encoding='utf-8'))['samples']
        self.assertEqual(graph_sequence(projection_harness()),expected)

    def test_repeated_detached_inputs_reuse_graph_and_retain_earlier_responses(self):
        h=projection_harness()
        h.lua.execute('''
            topologyBuilds=0
            local build=p.BuildClientGraphTopology
            function p:BuildClientGraphTopology(...) topologyBuilds=topologyBuilds+1;return build(self,...) end
            local first=p:BuildClientGraphProjectionWithCache(run,run.parties.P01,nil,cache).graph
            local frozenInput=cache.sourceGraph
            local before=_HttpService:JSONEncode(first)
            for i=1,100 do
                run=_MasterDataValueLogic:CopyValue(run)
                assert(p:BuildClientGraphProjectionWithCache(run,run.parties.P01,nil,cache).graph==first)
            end
            assert(topologyBuilds==1)
            run.frozenNodeLayout.N1.x=500
            local changed=p:BuildClientGraphProjectionWithCache(run,run.parties.P01,nil,cache).graph
            assert(changed~=first and changed.nodeLayout~=first.nodeLayout)
            assert(changed.nodeLayout.N2==first.nodeLayout.N2 and changed.edgeOrder==first.edgeOrder)
            assert(changed.nodeLayout.N1.x==500 and _HttpService:JSONEncode(first)==before)
            assert(topologyBuilds==1)
            run.parties.P01.eventRevealedNodes={N4=true}
            local revealed=p:BuildClientGraphProjectionWithCache(run,run.parties.P01,nil,cache).graph
            assert(revealed.nodeLayout.N4.nodeType=='BOSS' and first.nodeLayout.N4==nil and topologyBuilds==2)
            assert(cache.sourceGraph==frozenInput,'knowledge changes must not recopy the unchanged frozen graph')
            -- Only detached serialized responses reach clients; changing one cannot poison the cache.
            local client=_HttpService:JSONDecode(_HttpService:JSONEncode(revealed))
            client.nodeLayout.N4.nodeType='WRONG'
            assert(p:BuildClientGraphProjectionWithCache(run,run.parties.P01,nil,cache).graph.nodeLayout.N4.nodeType=='BOSS')
        ''')

    def test_cache_is_component_owned_run_scoped_and_not_saved(self):
        h=projection_harness()
        h.load_class('PlayerRunStateClientProjectionSupportLogic',{'ProjectClientManual'})
        h.load_class('PlayerRunStateComponent',{'ProjectClientRunManual','ReleaseEphemeralRuntime','OnEndPlay'})
        h.lua.execute('''
            -- Isolate unrelated party/HUD projections while exercising real component cache ownership.
            function p:ProjectClientManualWithGraphCache(manual,c)
                if manual==nil then return nil end
                return self:BuildClientGraphProjectionWithCache(manual,manual.parties.P01,nil,c)
            end
            _ExplorationEquipmentReservationDomainLogic={Detach=function() end}
            local a=setmetatable({_T={},Entity={Id='a'}},{__index=_PlayerRunStateComponent})
            local b=setmetatable({_T={},Entity={Id='b'}},{__index=_PlayerRunStateComponent})
            function a:EnsureEphemeralRuntimeState() return self._T end
            a._T.ephemeralRuns={};a._T.ephemeralDrafts={};a._T.ephemeralSettlementDrafts={}
            local wrapper={runId='same-id',manual=run}
            local before=_HttpService:JSONEncode(wrapper)
            local ga=a:ProjectClientRunManual(wrapper).graph
            local gb=b:ProjectClientRunManual(wrapper).graph
            assert(ga~=gb and a._T.clientGraphProjection~=b._T.clientGraphProjection)
            assert(a:ProjectClientRunManual(wrapper).graph==ga)
            assert(_HttpService:JSONEncode(wrapper)==before)
            wrapper.runId='next-run';assert(a:ProjectClientRunManual(wrapper).graph~=ga)
            a:ReleaseEphemeralRuntime('next-run');assert(a._T.clientGraphProjection==nil)
            a:ProjectClientRunManual(wrapper);a:OnEndPlay();assert(a._T.clientGraphProjection==nil)
            b:ProjectClientRunManual({runId='',manual=nil});assert(b._T.clientGraphProjection==nil)
        ''')


class MemberIdentityOptimization(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('MasterDataValueLogic',{'CopyValue','CopyJsonSafe'})
        self.h.load_class('PlayerRunStateComponent',{'ReconcileMemberIdentities','ReplaceData'})
        self.h.lua.execute('''
            r=_PlayerRunStateComponent
            original={schemaVersion=1,dataVersion=7,version=9,state='ACTIVE_WAITING_INPUT',
                receipts={once=true},run={runId='identity',version=9,storageModel='EPHEMERAL_RUN_V1',
                pendingBattle={battleId='unclaimed'},manual={playerPartyId='P01',parties={P01={snapshots={
                    {characterId='c1',displayName='Present',baseName='Base',shieldStacks={}},
                    {characterId='c2',displayName='Present2'}}}}}}}
            r._T.ephemeralRuns={identity={data=original,mode='MANUAL',originMode='MANUAL'}}
            r.PayloadJson=_HttpService:JSONEncode({dataVersion=7,version=9,
                run={runId='identity',storageModel='EPHEMERAL_RUN_V1'}})
            characters={FindCharacter=function(_,id)
                return id=='c1' and {displayName='Recovered',baseName='Base recovered'} or nil
            end}
            copies=0
            local copy=_MasterDataValueLogic.CopyValue
            function _MasterDataValueLogic:CopyValue(value) copies=copies+1;return copy(self,value) end
        ''')

    def test_no_change_and_unresolvable_names_do_not_copy_or_publish(self):
        self.h.lua.execute('''
            local payload=r.PayloadJson
            for i=1,100 do assert(not r:ReconcileMemberIdentities(characters).changed) end
            assert(copies==0 and r:GetEphemeralRuntimeData('identity')==original and r.PayloadJson==payload)
            original.run.manual.parties.P01.snapshots[2].displayName=''
            assert(not r:ReconcileMemberIdentities(characters).changed and copies==0)
        ''')

    def test_actual_repair_is_detached_idempotent_and_preserves_receipts_and_empty_runtime_tables(self):
        self.h.lua.execute('''
            original.run.manual.parties.P01.snapshots[1].displayName=''
            local header=r.PayloadJson
            local result=r:ReconcileMemberIdentities(characters)
            local saved=r:GetEphemeralRuntimeData('identity')
            assert(result.changed and result.count==1 and copies==2)
            assert(saved~=original and original.run.manual.parties.P01.snapshots[1].displayName=='')
            assert(saved.run.manual.parties.P01.snapshots[1].displayName=='Recovered')
            assert(saved.run.manual.parties.P01.snapshots[1].baseName=='Base recovered')
            assert(type(saved.run.manual.parties.P01.snapshots[1].shieldStacks)=='table')
            assert(saved.receipts.once and saved.run.pendingBattle.battleId=='unclaimed')
            assert(saved.version==9 and saved.dataVersion==7 and r.PayloadJson==header)
            assert(not r:ReconcileMemberIdentities(characters).changed and copies==2)
        ''')

    def test_legacy_saved_shape_repairs_then_reloads_without_losing_other_fields(self):
        self.h.lua.execute('''
            original.run.storageModel=nil;original.run.manual.parties.P01.snapshots[1].displayName=''
            r:ReplaceData(original)
            local borrowed=r:GetData()
            assert(r:ReconcileMemberIdentities(characters).changed and copies==1)
            assert(borrowed.run.manual.parties.P01.snapshots[1].displayName=='')
            local saved=_HttpService:JSONDecode(r.PayloadJson)
            assert(saved.receipts.once and saved.version==9 and saved.dataVersion==7)
            assert(saved.run.pendingBattle.battleId=='unclaimed' and saved.run.storageModel==nil)
            assert(saved.run.manual.parties.P01.snapshots[1].displayName=='Recovered')
            r.CachedData=nil;r.CachedJson=''
            assert(not r:ReconcileMemberIdentities(characters).changed and copies==1)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
