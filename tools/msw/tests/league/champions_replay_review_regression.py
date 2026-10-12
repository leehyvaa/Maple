"""Regression for the replay exception reproduced by the actual Maker QA suite."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class ChampionsReplayReview(unittest.TestCase):
    def test_versioned_party_map_retains_metadata_without_duplicate_battles(self):
        h = create_harness()
        h.load_class("ChampionsSimulationDomainLogic", {"BuildChampionshipRawReplay"})
        h.lua.execute("""
            _DungeonCatalogLogic = {GetDungeon=function() return {displayName='fixture'} end}
            _ChampionsSimulationDomainLogic.ProjectReplayNodeLayout = function() return {} end
            local battle = {winner='PARTY', cues={{type='END'}}}
            local party = {partyId='P01', hpPercent=70, snapshots={{characterId='C1'}},
                lastCombatReplay=battle}
            local simulation = {run={parties={schemaVersion=1, P01=party},
                autoBattleReplays={battle}}}
            local replay = _ChampionsSimulationDomainLogic:BuildChampionshipRawReplay(
                {memberIds={'C1'}}, {dungeonId='fixture'}, simulation, 'SAFE', 1)
            assert(replay.parties.schemaVersion == 1, 'party map schema metadata was lost')
            assert(replay.parties.P01.hpPercent == 70)
            assert(replay.parties.P01.lastCombatReplay == nil, 'last battle was duplicated')
            assert(#replay.battleReplays == 1 and replay.battleReplays[1].winner == 'PARTY')
            replay.parties.P01.snapshots[1].characterId = 'changed'
            replay.battleReplays[1].winner = 'changed'
            assert(party.snapshots[1].characterId == 'C1', 'projection exposed mutable run state')
            assert(battle.winner == 'PARTY' and party.lastCombatReplay == battle)
        """)


    def test_raw_replay_uses_array_frozen_session_roles(self):
        h = create_harness()
        h.load_class("AsyncSnapshotLogic")
        h.load_class("ExplorationFrozenLayoutSupportLogic")
        h.load_class("AutoExplorationSimulationLogic", {"BuildDungeonLayoutSnapshotForSession"})
        h.load_class("ChampionsSimulationDomainLogic", {"BuildChampionshipRawReplay"})
        h.lua.execute("""
            local reads=0
            _DungeonCatalogLogic={
                GetDungeon=function() return {displayName='fixture'} end,
                GetNode=function() reads=reads+1;return {nodeId='N1',nodeType='MONSTER',x=100,y=0} end}
            local graph={nodeOrder={'N1'},presentationNodes={{nodeId='N1'}}}
            local frozenNode={nodeId='N1',nodeType='FARMING',x=100,y=0,presentationOrder=1}
            _ExplorationRunVersionLogic={RunRuleVersion='fixture',GraphSchemaVersion=1,AutoSnapshotRuleVersion=1}
            _DungeonCatalogLogic.GetGraph=function() return graph end
            _DungeonCatalogLogic.BuildEnvironmentDeclarationForLayout=function() return {} end
            _DungeonExplorationRulesLogic={BuildSessionNodeLayout=function()
                return {ok=true,graph=graph,nodeLayout={N1=frozenNode},metadata={}} end}
            local layout=_AutoExplorationSimulationLogic:BuildDungeonLayoutSnapshotForSession(1,
                {dungeonId='fixture',nodeMapId='fixture'},'champions:fixture')
            assert(layout.nodes[1].nodeId=='N1' and layout.nodes.N1==nil,'producer must yield an array')
            local context={dungeonId='fixture',frozenInput={dungeonLayout=layout}}
            local replay=_ChampionsSimulationDomainLogic:BuildChampionshipRawReplay(
                {memberIds={'C1'}},context,{run={graph=graph,parties={P01={partyId='P01'}}}},'SAFE',1)
            assert(replay.graph.nodeLayout.N1.nodeType=='FARMING','session role replaced by catalog role')
            assert(replay.graph.nodeLayout.N1.x==100 and reads==0)
            replay.graph.nodeLayout.N1.nodeType='changed'
            assert(frozenNode.nodeType=='FARMING' and layout.nodes[1].nodeType=='FARMING',
                'projection mutated frozen source')
        """)

    def test_layout_projection_uses_retained_map_and_legacy_fallbacks(self):
        h = create_harness()
        h.load_class("ChampionsSimulationDomainLogic", {"ProjectReplayNodeLayout"})
        h.lua.execute("""
            local reads=0
            _DungeonCatalogLogic={GetNode=function(_,id) reads=reads+1
                return {nodeId=id,nodeType='MONSTER',x=100,y=0} end}
            local graph={nodeOrder={'N1'}}
            local retained={N1={nodeId='N1',nodeType='ALTAR',x=100,y=0}}
            local p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,{},
                {graph=graph,frozenNodeLayout=retained})
            assert(p.N1.nodeType=='ALTAR' and reads==0)
            local keyed={dungeonLayout={nodes={N1={nodeId='N1',nodeType='PORT',x=100,y=0}}}}
            p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,keyed,{graph=graph})
            assert(p.N1.nodeType=='PORT' and reads==0)
            p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,{},
                {graph={nodes={{nodeId='N1',nodeType='EVENT',x=100,y=0}}}})
            assert(p.N1.nodeType=='EVENT' and reads==0)
            p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,{}, {graph=graph})
            assert(p.N1.nodeType=='MONSTER' and reads==1)
        """)


class ChampionsSharedBossScoreRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class('ChampionsSimulationDomainLogic')
        cls.h.load_class('MasterDataValueLogic')
        cls.h.load_class('AsyncSnapshotLogic')
        cls.h.load_class('SharedBossCombatPolicyLogic')

    def setUp(self):
        self.h.lua.execute('''
            domain=_ChampionsSimulationDomainLogic
            _DungeonResultReportLogic={Build=function() return {summary={outcomeCode='SUCCESS'}} end,
                BuildTraceStatsForParty=function() return {} end}
            -- Numeric scoring is a port here; the authored adapter, committed receipt and restoration are real.
            _ChampionsLeaguePolicyLogic={GetRuleInteger=function() return 0 end,
                ScoreChampionsDungeonResult=function(_,sim)
                    observed={bossStatus=sim.summary.bossSessionStatus,hidden=sim.report.summary.hiddenBossDefeated}
                    return {score=observed.bossStatus=='VICTORY' and 100 or 10,outcomeCode='SUCCESS'}
                end}
            run={playerPartyId='P01',rules={bossCombatMode='SHARED_INCREMENTAL_V1'},
                parties={P01={state='FINISHED_SUCCESS'},P02={state='FINISHED_SUCCESS'},P03={state='FINISHED_SUCCESS'}},
                environment={bossEncounters={},bossSession={status='VICTORY',participantOrder={'P03'}}}}
            oldReport={retained='report'};oldSummary={retained='summary'}
            simulation={run=run,report=oldReport,summary=oldSummary,winner='original'}
            squad={combatants={}}
        ''')

    def test_committed_main_win_follows_contributors_without_reusing_legacy_session(self):
        self.h.lua.execute('''
            run.environment.bossEncounters.main={bossKind='MAIN',state='DEFEATED',settlementReceipt={rows={
                {partyId='P01',eligible=false},{partyId='P02',eligible=true}}}}
            local result=domain:ScoreSharedChampionshipParty(simulation,squad,'P02',{})
            assert(result.bossWin and result.score==100,'committed shared boss win was omitted')
            assert(domain:ScoreSharedChampionshipParty(simulation,squad,'P01',{}).bossWin,
                'battle win must not change the separate loot eligibility threshold')
            result=domain:ScoreSharedChampionshipParty(simulation,squad,'P03',{})
            assert(not result.bossWin and result.score==10,'stale legacy session credited a non-contributor')
            assert(run.playerPartyId=='P01' and simulation.report==oldReport and simulation.summary==oldSummary)
            assert(simulation.winner=='original' and run.environment.bossEncounters.main.settlementReceipt.rows[1].eligible==false)
        ''')

    def test_hidden_and_dimensional_wins_require_the_owners_committed_receipt(self):
        self.h.lua.execute('''
            run.environment.bossEncounters.hidden={bossKind='HIDDEN',state='DEFEATED',
                settlementReceipt={rows={{partyId='P02',eligible=true}}}}
            run.environment.bossEncounters.dimensional={bossKind='DIMENSIONAL',state='DEFEATED',
                settlementReceipt={rows={{partyId='P03',eligible=true}}}}
            assert(domain:ScoreSharedChampionshipParty(simulation,squad,'P02',{}).bossWin)
            assert(observed.hidden==true and observed.bossStatus=='IDLE')
            assert(domain:ScoreSharedChampionshipParty(simulation,squad,'P03',{}).bossWin)
            assert(observed.hidden==false and observed.bossStatus=='IDLE')
            assert(not domain:ScoreSharedChampionshipParty(simulation,squad,'P01',{}).bossWin)
            run.environment.bossEncounters.hidden.settlementReceipt=nil
            assert(not domain:ScoreSharedChampionshipParty(simulation,squad,'P02',{}).bossWin,
                'uncommitted defeat released next-round attack buff')
        ''')

    def test_legacy_session_and_hidden_winner_keep_their_existing_scoring_contract(self):
        self.h.lua.execute('''
            run.rules={bossCombatMode='LEGACY'}
            run.environment.bossSession.participantOrder={'P02'}
            run.environment.hiddenBoss={defeatedByPartyId='P03'}
            assert(domain:ScoreSharedChampionshipParty(simulation,squad,'P02',{}).bossWin)
            assert(observed.bossStatus=='VICTORY')
            assert(domain:ScoreSharedChampionshipParty(simulation,squad,'P03',{}).bossWin and observed.hidden)
            assert(not domain:ScoreSharedChampionshipParty(simulation,squad,'P01',{}).bossWin)
        ''')

    def test_owner_job_excludes_shared_boss_authority_and_preserves_archive_source(self):
        self.h.load_class('ChampionsMatchDomainLogic', {'BuildOwnerChampionshipJob', 'ResolvePendingChampionshipJob'})
        self.h.lua.execute('''
            _SystemTextCatalogLogic={Get=function(_,key) return key end}
            local authority={state='ENGAGED',bossKind='MAIN',runtime={rng={state=1234},units={
                {partyId='P02',sourceCharacterId='rival-secret-character',ownerToken='rival-secret-owner'}}},
                contributionLedger={P02={private='rival-secret-ledger'}}}
            local archived={parties={P01={partyId='P01',sourceKind='PLAYER',hpPercent=75},
                P02={partyId='P02',sourceKind='USER_SNAPSHOT',nodeId='rival-secret-node'}},
                environment={bossHp=50,bossEncounters={main=authority}},battleReplays={}}
            local ref={cacheKey='K',bundle={dungeonId='D',dungeonName='fixture'},
                viewer={partyId='P01',jobId='J',championshipRound=true,rewardMode='PRACTICE',
                    snapshot={memberIds={'own-character'}}}}
            local job=_ChampionsMatchDomainLogic:BuildOwnerChampionshipJob({},'owner',ref,archived)
            local encoded=_HttpService:JSONEncode(job)
            assert(not string.find(encoded,'rival-secret-',1,true),
                'shared boss authority escaped the per-viewer replay projection')
            assert(job.replay.environment.bossHp==50 and job.replay.parties.P01.hpPercent==75)
            assert(archived.environment.bossEncounters.main==authority)
            assert(authority.runtime.units[1].sourceCharacterId=='rival-secret-character')
            assert(archived.parties.P02.nodeId=='rival-secret-node')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
