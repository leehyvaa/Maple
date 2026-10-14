"""Detection direction, image orientation, and legacy saved-run compatibility.

Runs production mLua methods with native UI ports. Maker verification is separate.
"""
import unittest

from exploration_journal_regression import footprint_harness


class FootprintDirectionRegression(unittest.TestCase):
    def harness(self):
        h = footprint_harness()
        h.load_class("RivalEncounterPolicyLogic", {"TraceIntelHasDirection", "GetObservedTraceEvidence"})
        return h

    def test_detection_boundary_and_all_eight_image_directions_preserve_age_tiers(self):
        h = self.harness()
        h.lua.execute('''
            local p=setupPresenter()
            local directions={{240,0,270},{-240,0,90},{0,240,0},{0,-240,180},
                {240,240,315},{-240,240,45},{240,-240,225},{-240,-240,135}}
            for _,difference in ipairs({-6,-5,2,3,7,8,12,13}) do
                for _,direction in ipairs(directions) do
                    local run,viewer=scenario();viewer.sense=10+difference
                    run.graph.nodeLayout={N1={x=0,y=0},N2={x=direction[1],y=direction[2]}}
                    local source=rawTrace('P02',7,12,'N1','N2',10)
                    run.traces={N1={source}};scan(run,viewer,'N1')
                    local traces=projected(run,viewer)
                    p:RenderFootprints(run,viewer,traces)
                    local mark=p.Markers['EDGE_N1:N2_1']
                    if difference==-6 then
                        assert(#traces==0 and (mark==nil or not mark.entity.Enable))
                    else
                        local trace=traces[1]
                        assert(#traces==1 and trace.directionKnown and trace.fromNodeId=='N1' and trace.toNodeId=='N2')
                        assert(mark.entity.Enable and math.abs(mark.entity.UITransformComponent.UIRotation.z%360-direction[3])<0.001)
                        assert((trace.ageTicks~=nil)==(difference>=8),'direction must not promote exact age')
                        assert((trace.freshness~='UNKNOWN')==(difference>=3),'direction must not promote freshness')
                        assert((trace.health~=nil)==(difference>=13),'direction must not promote condition')
                        local evidence=_RivalEncounterPolicyLogic:GetObservedTraceEvidence(run,viewer,'P02')
                        assert(evidence.directionKnown and evidence.nodeId=='N2')
                        assert((evidence.age~=nil)==(difference>=3))
                        local summary=_PlayerRunStateClientProjectionSupportLogic:ProjectClientTraceIntel(viewer.lastTraceIntel)
                        assert(summary.fromNodeId=='N1' and summary.toNodeId=='N2' and summary.partyId==nil)
                        local text=p:TraceText(trace)
                        assert(not string.find(text,'N1',1,true) and not string.find(text,'N2',1,true))
                        assert(not string.find(text,'direction_unknown',1,true))
                    end
                end
            end
        ''')

    def test_legacy_tick_and_turn_saves_reload_without_rewriting_history_or_receipts(self):
        h = self.harness()
        h.load_class("MasterDataValueLogic")
        h.load_class("ExplorationJournalCodecLogic")
        h.lua.execute('''
            local codec=_ExplorationJournalCodecLogic
            local function roundtrip(run)
                local packed=codec:Pack({1,run},nil);assert(packed.ok)
                local unpacked=codec:Unpack(_HttpService:JSONDecode(_HttpService:JSONEncode(packed.packet)),nil)
                assert(unpacked.ok)
                local applied=codec:Apply({},unpacked.value);assert(applied.ok)
                return applied.value
            end
            for _,legacyClock in ipairs({false,true}) do
                local run,viewer=scenario();viewer.sense=10
                local source=rawTrace('P02',7,12,'N2','N1',10)
                if legacyClock then
                    source.createdTick=nil;source.expiresTick=nil;source.createdTurn=7;source.expiresTurn=12
                end
                local key=_ExplorationJournalDomainLogic:GetTraceKey(source,'N1')
                run.traces={N1={source}}
                viewer.knownFootprints={[key]={nodeId='N1',tier='PRESENCE_ONLY',rank=2,noticeId=4,
                    directionKnown=false,fromNodeId='',toNodeId='',segmentFromNodeId='N1',segmentToNodeId='N2'}}
                viewer.explorationJournal={{sequence=9,nodeId='N1',turn=7,kind='TRACE',
                    details={schemaVersion=1,tier='PRESENCE_ONLY',fromNodeId='',toNodeId=''}}}
                viewer.journalSequence=9;viewer.footprintSequence=4
                viewer.pendingActivity={kind='WAIT',legacyReceipt='unclaimed'}
                viewer.rivalIntelByPartyId={P02={schemaVersion=1,trace={tier='PRESENCE_ONLY',nodeId='N1',
                    fromNodeId='',toNodeId='',sourceTraceKey=key,traceCreatedTick=source.createdTick,
                    traceCreatedTurn=source.createdTurn,expiresTick=120}}}
                run.compatibilityReceipt={operationId='paid-once',applied=true,quantity=7}
                local original=copy(run)
                local loaded=roundtrip(run)
                local observer=loaded.parties.P01
                local history=copy(observer.explorationJournal)
                local known=copy(observer.knownFootprints)
                for pass=1,2 do
                    local traces=projected(loaded,observer)
                    assert(#traces==1 and traces[1].fromNodeId=='N2' and traces[1].toNodeId=='N1')
                    assert(traces[1].directionKnown and traces[1].ageTicks==nil and traces[1].health==nil)
                    local evidence=_RivalEncounterPolicyLogic:GetObservedTraceEvidence(loaded,observer,'P02')
                    assert(evidence.directionKnown and evidence.fromNodeId=='N2' and evidence.nodeId=='N1' and evidence.age==nil)
                    assert(codec:Diff(history,observer.explorationJournal).value[1]==0)
                    assert(codec:Diff(known,observer.knownFootprints).value[1]==0)
                    assert(observer.pendingActivity.legacyReceipt=='unclaimed' and observer.journalSequence==9)
                    assert(loaded.compatibilityReceipt.operationId=='paid-once' and loaded.compatibilityReceipt.quantity==7)
                    assert(loaded.traces.N1[1].fromNodeId=='N2' and loaded.traces.N1[1].toNodeId=='N1')
                    loaded=roundtrip(loaded);observer=loaded.parties.P01
                end
                assert(codec:Diff(original,run).value[1]==0,'input save copy must remain untouched')
                loaded.traces.N1=nil
                assert(#projected(loaded,observer)==0,'removed source cannot restore a footprint')
                local evidence=_RivalEncounterPolicyLogic:GetObservedTraceEvidence(loaded,observer,'P02')
                assert(not evidence.directionKnown,'missing legacy source must not invent a direction')
            end
        ''')

    def test_missing_endpoints_and_unknown_legacy_identity_do_not_invent_direction(self):
        h = self.harness()
        h.lua.execute('''
            local p=setupPresenter();local run,viewer=scenario()
            p:RenderFootprints(run,viewer,{{nodeId='N1',tier='PRESENCE_ONLY',
                segmentFromNodeId='N1',segmentToNodeId='N2'}})
            assert(p.Markers['EDGE_N1:N2_1']==nil,'unordered endpoints cannot orient artwork')
            run.traces={N1={rawTrace('P02',7,12,'N2','N1',10)}}
            viewer.rivalIntelByPartyId={P02={trace={tier='PRESENCE_ONLY',nodeId='N1',expiresTick=120}}}
            assert(not _RivalEncounterPolicyLogic:GetObservedTraceEvidence(run,viewer,'P02').directionKnown)
            viewer.rivalIntelByPartyId.P02.trace.traceCreatedTick=70
            assert(_RivalEncounterPolicyLogic:GetObservedTraceEvidence(run,viewer,'P02').directionKnown)
            table.insert(run.traces.N1,rawTrace('P02',7,12,'N1','N2',10))
            assert(not _RivalEncounterPolicyLogic:GetObservedTraceEvidence(run,viewer,'P02').directionKnown,
                'two different passages with the same legacy timestamp are ambiguous')
            viewer.rivalIntelByPartyId.P02.trace.sourceTraceKey='another-source'
            assert(not _RivalEncounterPolicyLogic:GetObservedTraceEvidence(run,viewer,'P02').directionKnown)
            run.graph.edgeOrder={}
            p:RenderFootprints(run,viewer,{{nodeId='N1',tier='PRESENCE_ONLY',fromNodeId='N2',toNodeId='N1'}})
            assert(p.Markers['EDGE_N2:N1_1']==nil,'hidden graph edges remain hidden')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
