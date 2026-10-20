"""Actual encounter, response and notice methods; movement, catalog and UI are ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RivalRetreatNoticeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('RivalEncounterPolicyLogic', {'CanCooperateWithParty','HasOtherActiveAlliance'})
        self.h.load_class('ManualExplorationEncounterDomainLogic', {
            'PrepareSquadEncounter', 'ResolveEncounterChoice', 'SupportResolveAttackEncounterChoice',
            'SupportRecordRivalRetreat', 'SupportResolvePostEncounterArrival', 'ApplyEncounterRetreat'})
        self.lua.execute('''
        _LiveAutoExplorationHandoffLogic={HasLiveJob=function()return false end}
        _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(_,r,p) return r.playerPartyId==p.partyId end}
        _ExplorationRuleCatalogLogic={GetInteger=function(_,k)
            return ({MOBILITY_BASE=10,MANUAL_PARTY_PERCENT_CAP=100,
                MANUAL_RETREAT_TRACE_GAIN=10,MANUAL_RETREAT_BASE_SUPPLY_COST=1})[k] or 1 end}
        _AutoExplorationPathfindingLogic={ChooseVacantRetreatNeighbor=function(_,r,p)
            return {blocked=r.blocked==true,nodeId=p.lastNodeId} end}
        _ManualExplorationPartyDomainLogic={AfterPartyRelocated=function(_,r,p,n) p.nodeId=n end}
        _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,n) p.supply=n end}
        _DungeonExplorationRulesLogic={GetRetreatSupplyCost=function() return 1 end,
            GetRetreatMobility=function(_,s,t,m) return m end}
        _ManualExplorationNodeDomainLogic={HandlePlayerArrivalNode=function(_,r) return r.arrival end}
        _AutoExplorationPolicyCatalogLogic={GetSurvivalDirective=function() return 'SAFE' end}
        local authoredRivalPolicy=_RivalEncounterPolicyLogic
        _RivalEncounterPolicyLogic=setmetatable({GetKnownRivalNodeId=function() return '' end,
            CanSenseAdjacentRival=function(_,p) return p.partyId=='R' end,
            ResolveActingDirective=function() return 'SAFE' end,
            ChooseEncounterActionDetail=function() return {action='RETREAT'} end},{__index=authoredRivalPolicy})
        _AutoExplorationDecisionLogic={BuildEncounterSituation=function() return {} end}
        _CombatSpatialCatalogLogic={GetInteger=function() return 1000 end}
        local d=_ManualExplorationEncounterDomainLogic
        d.BuildSquadEncounterIntel=function() return {} end
        d.StartRivalBattle=function(_,r) r.battle=true;return {ok=true} end
        function setup()
            p={partyId='P',state='ACTIVE',nodeId='DEST',lastNodeId='P_LAST',trace=0,supply=100,
                mobility=10,snapshots={},pendingEncounter={kind='SQUAD',otherPartyId='R',
                    entrantPartyId='P',rivalChoice='RETREAT',detectionState='MUTUAL',
                    retreatAvailable=true,postStop='NODE_DEFERRED'}}
            rival={partyId='R',state='ACTIVE',nodeId='DEST',lastNodeId='R_LAST',trace=0,supply=100,
                mobility=20,snapshots={}}
            run={playerPartyId='P',parties={P=p,R=rival},arrival='MINIGAME'}
        end
        ''')

    def test_hidden_and_visible_escape_preserve_destination_activity(self):
        self.lua.execute('''
        local d=_ManualExplorationEncounterDomainLogic
        for _,arrival in ipairs({'MINIGAME','EVENT_PRESENTATION','NONE'}) do
            setup();run.arrival=arrival
            assert(d:PrepareSquadEncounter(run,p,rival,'NODE_DEFERRED')==arrival)
            assert(run.rivalRetreated==true and rival.nodeId=='R_LAST' and not run.battle)
            setup();run.arrival=arrival
            assert(d:ResolveEncounterChoice(run,p,'COOPERATE')==arrival)
            assert(run.rivalRetreated==true and rival.nodeId=='R_LAST' and not run.battle)
            setup();run.arrival=arrival
            assert(d:ResolveEncounterChoice(run,p,'ATTACK')==arrival)
            assert(run.rivalRetreated==true and not run.battle)
        end
        ''')

    def test_blocked_inactive_own_retreat_and_npc_do_not_claim_enemy_escape(self):
        self.lua.execute('''
        local d=_ManualExplorationEncounterDomainLogic
        setup();run.blocked=true
        assert(d:ResolveEncounterChoice(run,p,'COOPERATE')=='SQUAD_ENCOUNTER')
        assert(run.rivalRetreated==nil)
        setup();rival.state='DEFEATED'
        assert(d:ResolveEncounterChoice(run,p,'COOPERATE')=='MINIGAME')
        assert(run.rivalRetreated==nil)
        setup();assert(d:ResolveEncounterChoice(run,p,'RETREAT')=='RETREAT_SUCCESS')
        assert(run.rivalRetreated==nil)
        setup();d:SupportRecordRivalRetreat(run,rival);assert(run.rivalRetreated==nil)
        setup();rival.mobility=1
        assert(d:ResolveEncounterChoice(run,p,'ATTACK')=='RIVAL_REPLAY')
        assert(run.battle and run.rivalRetreated==nil)
        ''')

    def test_command_response_carries_once_without_persisting_notice(self):
        self.h.load_class('ManualExplorationCommandDomainLogic', {'SupportApplyCommandCore'})
        self.h.load_class('PlayerRunStateSupportLogic', {'SupportBuildManualCommandResult'})
        self.h.load_class('ManualExplorationMapGraphRequestPresenterLogic', {'SupportPresentRivalRetreatNotice'})
        self.lua.execute('''
        setup()
        _DimensionalInvasionDomainLogic={HasPendingPlayerBattle=function() return false end}
        _ManualExplorationEnvironmentDomainLogic={UpdateEarthquake=function() end,UpdateEnvironment=function() return {ok=true} end}
        local c=_ManualExplorationCommandDomainLogic
        c.ValidateApplyCommandPreconditions=function() return {ok=true,party=p} end
        c.AppendTrace=function() end
        c.ExecuteApplyCommandAction=function()
            return {ok=true,stop=_ManualExplorationEncounterDomainLogic:ResolveEncounterChoice(run,p,'COOPERATE')}
        end
        local applied=c:SupportApplyCommandCore(run,'P','ENCOUNTER_CHOICE','COOPERATE',1,'v1','v1')
        assert(applied.rivalRetreated and applied.stopReason=='MINIGAME')
        assert(run.rivalRetreated==nil,'notice leaked into stored aggregate')
        local state={version=3,run={runId='run-test',manual=run}}
        local handle={EncodeData=function() return '{}' end,Success=function(_,r,v) return {run=r,version=v} end}
        local result=_PlayerRunStateSupportLogic:SupportBuildManualCommandResult(state,handle,applied,nil,'ENCOUNTER_CHOICE','a')
        assert(result.rivalRetreated==true and result.version==4)
        _PresentationCopyCatalogLogic={Text=function(_,k) assert(k=='ui.manual.rival_fled');return '적이 도망갔다!' end}
        notices={};_NoticePopupLogic={ShowNotice=function(_,n) table.insert(notices,n) end}
        _ManualExplorationMapGraphRequestPresenterLogic:SupportPresentRivalRetreatNotice(result)
        assert(#notices==1 and notices[1].message=='적이 도망갔다!')
        assert(notices[1].dedupKey=='rival-retreat:run-test:4' and notices[1].resetPolicy=='KEEP_ONCE')
        c.ExecuteApplyCommandAction=function() return {ok=true,stop='NONE'} end
        local nextResult=c:SupportApplyCommandCore(run,'P','ENCOUNTER_CHOICE','COOPERATE',1,'v1','v1')
        assert(nextResult.rivalRetreated==false)
        _ManualExplorationMapGraphRequestPresenterLogic:SupportPresentRivalRetreatNotice(nextResult)
        assert(#notices==1)
        ''')


if __name__ == '__main__':
    unittest.main()
