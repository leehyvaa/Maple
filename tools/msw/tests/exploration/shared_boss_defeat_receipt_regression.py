"""Shared boss join and defeat receipts through the authored domain methods.

Combat runtime construction and HP projection use explicit ports. This host fixture
does not stand in for a Maker build or a live battle.
"""
import unittest

import injury_v3_regression


class SharedBossDefeatReceiptRegression(unittest.TestCase):
    def setUp(self):
        self.base = injury_v3_regression.InjuryV3Regression()
        self.base.setUp()
        self.h = self.base.h
        self.h.load_class("SharedBossEncounterDomainLogic")
        self.h.load_class("ExplorationRunQueryLogic")
        self.h.load_class("AutoExplorationCombatLogic")
        # 5ee0524f0: StartAutoReplay asks the real party-identity policy (replacing the base fixture's stub).
        self.h.load_class("AutoExplorationPartyIdentityLogic")
        # The captured entrance roster is built by the real spawn-cue emitter.
        self.h.load_class("HeadlessCombatLogic", {"EmitBattleSpawnCues", "BuildBossSpawnDetail"})
        self.lua = self.h.lua
        self.lua.execute("""
            _DungeonContentRepositoryLogic = {GetDungeonMonsterPool=function()
                return {{monsterId='MON_BOSS'}}
            end}
            shared = _SharedBossEncounterDomainLogic
            shared.EnsureRuntime = function(self, run, encounter)
                encounter.runtime = encounter.runtime or {currentTick=0, units={}, projectiles={}}
                encounter.bossUnit = encounter.bossUnit or {hp=encounter.hp, maxHp=encounter.maxHp}
            end
            -- These ports isolate HP/combat construction; join, detach, defeat planning and receipts are real.
            shared.CommitParticipantHp = function() return {ok=true} end
            shared.CommitActiveParticipantHp = function() return {ok=true} end
            forcedRoll = 9999
            function sharedParty(id)
                return {partyId=id, nodeId='B', lastNodeId='prev', state='ACTIVE',
                    commandIndex=7, supply=20, mobility=10, actionGauge=100,
                    snapshots={{characterId=id..'_c', injurySeverity='NONE',
                        stats={vit=10,luck=10}}}}
            end
            function sharedRun()
                local members={p=sharedParty('p'), npc=sharedParty('npc'), keep=sharedParty('keep')}
                -- Defeat receipts exercise automatic joins; manual preparation is tested separately.
                return {seed=11, turn=1, state='ACTIVE', autoMode=true, playerPartyId='p', dungeonId='DUN_LOW_FOREST',
                    graph={bossNodeId='B'},
                    rules={bossCombatMode='SHARED_INCREMENTAL_V1'},
                    combatDefeatPolicy=domain:CreateCombatDefeatPolicy(),
                    environment={bossHp=100,bossMaxHp=100,bossDefeated=false,
                        hiddenBoss={active=true,defeated=false,nodeId='B',monsterId='MON_HIDDEN',
                            hp=100,maxHp=100,encounterState='ROAM'},
                        dimensionalBoss={active=true,defeated=false,nodeId='B',monsterId='MON_DIM',
                            hp=100,maxHp=100,encounterState='ROAM'},bossEncounters={}},
                    parties=members,partyOrder={'p','npc','keep'}}
            end
            function receiptCount(run)
                local count=0
                for key,_ in pairs(run.processedCombatDefeatKeys or {}) do
                    if key~='schemaVersion' then count=count+1 end
                end
                return count
            end
        """)

    def test_two_parties_and_repeat_participation_each_commit_one_defeat(self):
        self.lua.execute("""
            local run=sharedRun()
            for _,id in ipairs({'p','npc','keep'}) do
                assert(shared:TryJoinFromLegacy(run,run.parties[id],'MAIN',{}).joined)
            end
            local bossId=shared:InstanceId(run,'MAIN')
            local encounter=shared:GetEncounter(run,bossId)
            local firstParticipation=encounter.participantsByParty.p.participationId
            assert(shared:DetachParty(run,'p',bossId,'DEFEATED',false).ok)
            assert(shared:DetachParty(run,'npc',bossId,'DEFEATED',false).ok)
            assert(receiptCount(run)==2)
            assert(run.parties.p.lastCombatDefeat.injuryCause=='BOSS_FAILURE')
            assert(run.parties.npc.lastCombatDefeat.injuryCause=='BOSS_FAILURE')
            run.parties.p.commandIndex=run.parties.p.commandIndex+1
            run.parties.p.nodeId='B'
            assert(shared:TryJoinFromLegacy(run,run.parties.p,'MAIN',{}).joined)
            assert(encounter.participantsByParty.p.participationId~=firstParticipation)
            assert(shared:DetachParty(run,'p',bossId,'DEFEATED',false).ok)
            assert(receiptCount(run)==3)
        """)

    def test_hidden_and_dimensional_wipes_keep_their_injury_causes(self):
        self.lua.execute("""
            for kind,cause in pairs({HIDDEN='HIDDEN_BOSS_FAILURE',
                    DIMENSIONAL='DIMENSIONAL_BOSS_FAILURE'}) do
                local run=sharedRun()
                assert(shared:TryJoinFromLegacy(run,run.parties.p,kind,{}).joined)
                assert(shared:TryJoinFromLegacy(run,run.parties.keep,kind,{}).joined)
                local bossId=shared:InstanceId(run,kind)
                assert(shared:DetachParty(run,'p',bossId,'DEFEATED',false).ok)
                local loss=run.parties.p.lastCombatDefeat
                assert(loss~=nil and loss.injuryCause==cause)
                assert(loss.defeatKind==(kind..'_BOSS'))
                assert(receiptCount(run)==1)
            end
        """)

    def test_sweep_dead_parties_commits_each_wiped_participation(self):
        self.lua.execute("""
            local run=sharedRun()
            for _,id in ipairs({'p','npc','keep'}) do
                assert(shared:TryJoinFromLegacy(run,run.parties[id],'MAIN',{}).joined)
            end
            local encounter=shared:GetEncounter(run,shared:InstanceId(run,'MAIN'))
            for _,id in ipairs({'p','npc','keep'}) do
                local info=encounter.participantsByParty[id]
                table.insert(encounter.runtime.units, {participationId=info.participationId,
                    team='PARTY', alive=id=='keep', hp=id=='keep' and 1 or 0})
            end
            shared:SweepDeadParties(run,encounter)
            assert(receiptCount(run)==2 and shared:CountActive(encounter)==1)
            assert(run.parties.p.lastCombatDefeat~=nil)
            assert(run.parties.npc.lastCombatDefeat~=nil)
            assert(run.parties.keep.lastCombatDefeat==nil)
            shared:SweepDeadParties(run,encounter)
            assert(receiptCount(run)==2)
        """)

    def test_same_round_retry_is_idempotent_and_next_round_can_rejoin(self):
        self.lua.execute("""
            local run=sharedRun()
            local party=run.parties.p
            local first=shared:TryJoinFromLegacy(run,party,'HIDDEN',{})
            assert(first.joined)
            local encounter=shared:GetEncounter(run,first.bossInstanceId)
            local firstParticipation=encounter.participantsByParty.p.participationId
            local retry=shared:TryJoinFromLegacy(run,party,'HIDDEN',{})
            assert(retry.joined and retry.participationId==firstParticipation)
            assert(encounter.joinSerial==1)
            shared:EndRound(run,encounter,'TIME_LIMIT')
            assert(encounter.state=='IDLE' and party.state=='ACTIVE' and party.commandIndex==7)
            party.nodeId=encounter.nodeId -- moving boss collides before this party takes another action
            local nextRound=shared:TryJoinFromLegacy(run,party,'HIDDEN',{})
            assert(nextRound.joined and encounter.combatSerial==2 and encounter.joinSerial==2)
            assert(encounter.participantsByParty.p.participationId~=firstParticipation)
        """)

    def test_auto_explicit_request_id_changes_with_round(self):
        self.lua.execute("""
            local run=sharedRun()
            local party=run.parties.p
            -- 5ee0524f0: the auto join first asks whether an outer Run clock already owns time (idle here).
            _SharedBossClockSupportLogic={AdvanceAuthority=function()
                return {ok=false,code='CLOCK_ISOLATED'}
            end, IsAdvancing=function() return false end}
            local auto=_AutoExplorationCombatLogic
            assert(auto:ResolveSharedAutoBoss(run,party,'HIDDEN_BOSS',{})=='CLOCK_ISOLATED')
            local encounter=shared:GetEncounter(run,shared:InstanceId(run,'HIDDEN'))
            local first=encounter.participantsByParty.p.participationId
            assert(auto:ResolveSharedAutoBoss(run,party,'HIDDEN_BOSS',{})=='CLOCK_ISOLATED')
            assert(encounter.joinSerial==1 and encounter.participantsByParty.p.participationId==first)
            shared:EndRound(run,encounter,'TIME_LIMIT')
            assert(party.commandIndex==7 and encounter.state=='IDLE')
            party.nodeId=encounter.nodeId
            assert(auto:ResolveSharedAutoBoss(run,party,'HIDDEN_BOSS',{})=='CLOCK_ISOLATED')
            assert(encounter.combatSerial==2 and encounter.joinSerial==2)
            assert(encounter.participantsByParty.p.participationId~=first)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
