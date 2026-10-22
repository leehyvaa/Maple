"""Exercise authored retreat selection and defeat commits with isolated run tables."""
from pathlib import Path
import unittest
import injury_v3_regression

ROOT = Path(__file__).resolve().parents[4]


class BossRetreatRegression(unittest.TestCase):
    def setUp(self):
        self.base = injury_v3_regression.InjuryV3Regression()
        self.base.setUp()
        self.h = self.base.h
        for name in ('AutoExplorationPathfindingLogic', 'ExplorationRunQueryLogic'):
            self.h.load_class(name)

    def test_destinations_and_fallbacks(self):
        self.h.lua.execute((ROOT / 'tools/msw/fixtures/boss_retreat_cases.lua').read_text(encoding='utf-8'))

    def test_ordinary_retreat_avoids_occupancy_and_isolation(self):
        self.h.lua.execute((ROOT / 'tools/msw/fixtures/ordinary_retreat_cases.lua').read_text(encoding='utf-8'))

    def test_shared_boss_loss_detaches_and_commits_two_hop_retreat(self):
        self.h.load_class('ExplorationPartyHpDomainLogic')
        self.h.load_class('SharedBossEncounterDomainLogic')
        self.h.lua.execute('''
            fixture('NONE');forcedRoll=9999
            party.nodeId='B';party.lastNodeId='A';party.bossEngaged=true
            party.memberHpBp={schemaVersion=2,hero=0}
            _FixedPointMathLogic.BasisPointsPerPercent=function() return 100 end
            run.partyOrder={party.partyId};run.environment={closedEdges={}}
            run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},{edgeId='AX',fromNodeId='A',toNodeId='X'}}}
            local participation='boss:party'
            local info={active=true,state='ENGAGED',slotId=1,participationId=participation}
            local units={}
            for i,snapshot in ipairs(party.snapshots) do
                table.insert(units,{id=participation..':'..i,characterId=snapshot.characterId,
                    team='PARTY',partyId=party.partyId,participationId=participation,hp=0,maxHp=100,alive=false})
            end
            local enc={bossInstanceId='boss',bossKind='MAIN',state='ENGAGED',hp=500,maxHp=500,
                slots={participation,'',''},participantsByParty={[party.partyId]=info},contributionLedger={},
                runtime={units=units,projectiles={},currentTick=40,cues={}}}
            run.environment.bossEncounters={boss=enc}
            _SharedBossEncounterDomainLogic:SweepDeadParties(run,enc)
            assert(not party.bossEngaged and not info.active)
            -- The run froze the retreat-hop rule, so the two-node retreat walks B->A->X.
            assert(party.nodeId=='X' and party.lastNodeId=='A' and enc.hp==500)
            assert(party.lastCombatDefeat.viaNodeId=='A')
            assert(party.lastCombatDefeat.defeatKind=='BOSS' and party.lastCombatDefeat.destinationNodeId=='X')
            assert(run.stopReason=='COMBAT_DEFEAT_PUSHBACK')
            local again=_SharedBossEncounterDomainLogic:DetachParty(run,party.partyId,'boss','DEFEATED',false)
            assert(again.ok and again.code=='NOT_ACTIVE' and party.nodeId=='X')
        ''')

    def test_commit_retry_and_retirement_across_policy_versions(self):
        self.h.lua.execute("""
            for version=1,3 do
                for kind,cause in pairs({BOSS='BOSS_FAILURE',HIDDEN_BOSS='HIDDEN_BOSS_FAILURE',
                    DIMENSIONAL_BOSS='DIMENSIONAL_BOSS_FAILURE'}) do
                    fixture('NONE'); forcedRoll=9999
                    party.nodeId='B'; party.lastNodeId='A'
                    run.partyOrder={party.partyId}
                    run.environment={closedEdges={}}
                    run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                        edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},
                            {edgeId='AX',fromNodeId='A',toNodeId='X'}}}
                    if version==1 then run.combatDefeatPolicy=domain:CreateLegacyCombatDefeatPolicy()
                    elseif version==2 then
                        run.combatDefeatPolicy.schemaVersion=2
                        run.combatDefeatPolicy.algorithm='player-combat-injury-v2'
                        -- Saved v2 policies predate the frozen retreat-hop rule.
                        run.combatDefeatPolicy.defeatPushbackHops=nil
                    end
                    local result=domain:ApplyRegularCombatDefeat(run,party,'first',kind,cause,{})
                    assert(result.ok and not result.outcome.routed and party.nodeId=='X')
                    -- Policies frozen with the hop rule walk B->A->X one edge at a time; older ones jump B->X.
                    local perHop=version==3
                    assert(result.outcome.destinationNodeId=='X'
                        and party.lastNodeId==(perHop and 'A' or 'B'))
                    assert((result.outcome.viaNodeId or '')==(perHop and 'A' or ''))
                    local duplicate=domain:ApplyRegularCombatDefeat(run,party,'first',kind,cause,{})
                    assert(duplicate.ok and duplicate.duplicate and party.nodeId=='X')
                    party.nodeId='B'; party.snapshots[1].injurySeverity='HEAVY'
                    local retired=domain:ApplyRegularCombatDefeat(run,party,'second',kind,cause,{})
                    assert(retired.ok and retired.outcome.routed and party.state=='ROUTED')
                    assert(party.nodeId=='B')
                end
            end
        """)

    def test_shared_time_limit_loss_retreats_without_healing_boss(self):
        self.h.load_class('ExplorationPartyHpDomainLogic')
        self.h.load_class('SharedBossEncounterDomainLogic')
        self.h.lua.execute('''
            fixture('NONE');forcedRoll=9999
            _FixedPointMathLogic.BasisPointsPerPercent=function() return 100 end
            party.nodeId='B';party.lastNodeId='A';party.bossEngaged=true
            party.memberHpBp={schemaVersion=2,hero=10000}
            run.partyOrder={party.partyId};run.environment={closedEdges={}}
            run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},{edgeId='AX',fromNodeId='A',toNodeId='X'}}}
            local participation='boss:party'
            local enc={bossInstanceId='boss',bossKind='MAIN',state='ENGAGED',hp=321,maxHp=500,
                combatSerial=1,slots={participation,'',''},contributionLedger={},
                participantsByParty={[party.partyId]={active=true,state='ENGAGED',slotId=1,participationId=participation}},
                runtime={currentTick=2400,cues={},projectiles={},units={{id=participation..':1',
                    characterId='hero',team='PARTY',partyId=party.partyId,participationId=participation,hp=70,maxHp=100,alive=true}}}}
            run.environment.bossEncounters={boss=enc}
            _SharedBossEncounterDomainLogic:EndRound(run,enc,'TIME_LIMIT')
            assert(party.nodeId=='X' and not party.bossEngaged and party.state=='ACTIVE')
            assert(enc.hp==321 and enc.state=='IDLE')
            assert(run.stopReason=='COMBAT_DEFEAT_PUSHBACK' and party.lastCombatDefeat.defeatKind=='BOSS')
        ''')


class SharedBossDefeatFailureRegression(unittest.TestCase):
    def setUp(self):
        self.base = BossRetreatRegression()
        self.base.setUp()
        self.h = self.base.h
        for name in ('MasterDataValueLogic', 'ExplorationPartyHpDomainLogic',
                     'SharedBossEncounterDomainLogic'):
            self.h.load_class(name)
        self.h.lua.execute('''
            fixture('NONE');forcedRoll=9999
            _FixedPointMathLogic.BasisPointsPerPercent=function() return 100 end
            party.nodeId='B';party.lastNodeId='A';party.bossEngaged=true;party.state='ACTIVE'
            party.memberHpBp={schemaVersion=2,hero=10000}
            run.partyOrder={party.partyId};run.environment={closedEdges={}}
            run.rules={bossCombatMode='SHARED_INCREMENTAL_V1'}
            run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},{edgeId='AX',fromNodeId='A',toNodeId='X'}}}
            info={active=true,state='ENGAGED',slotId=1,participationId='boss:p'}
            enc={bossInstanceId='boss',bossKind='MAIN',state='ENGAGED',hp=321,maxHp=500,
                combatSerial=1,slots={'boss:p','',''},participantsByParty={p=info},
                contributionLedger={p={damage=179,tanking=0,healing=0}},
                runtime={currentTick=2400,terminal=true,cues={},projectiles={},units={
                    {id='boss',team='MONSTER',boss=true,hp=321,maxHp=500,alive=true},
                    {id='boss:p:1',characterId='hero',team='PARTY',partyId='p',
                        participationId='boss:p',hp=0,maxHp=100,alive=false}}}}
            enc.bossUnit=enc.runtime.units[1]
            run.environment.bossEncounters={boss=enc}
            shared=_SharedBossEncounterDomainLogic
        ''')

    def test_invalid_defeat_policy_keeps_participation_and_hp_for_retry(self):
        self.h.lua.execute('''
            local originalPolicy=run.combatDefeatPolicy
            run.combatDefeatPolicy={schemaVersion=999}
            local result=shared:DetachParty(run,'p','boss','DEFEATED',false)
            assert(not result.ok and result.code=='COMBAT_DEFEAT_POLICY_INVALID',
                'failed defeat was reported as a successful detach')
            assert(info.active and info.state=='ENGAGED' and enc.slots[1]=='boss:p')
            assert(party.bossEngaged and party.nodeId=='B' and party.memberHpBp.hero==10000)
            assert(#enc.runtime.units==2 and enc.bossUnit==enc.runtime.units[1])
            assert(run.processedCombatDefeatKeys==nil and run.lastCombatDefeat==nil)
            run.combatDefeatPolicy=originalPolicy
            assert(shared:DetachParty(run,'p','boss','DEFEATED',false).ok)
            assert(not info.active and party.nodeId=='X' and party.memberHpBp.hero==3000)
            assert(shared:DetachParty(run,'p','boss','DEFEATED',false).code=='NOT_ACTIVE')
        ''')

    def test_forced_exit_failure_restores_partial_hp_injury_and_ledger_changes(self):
        self.h.lua.execute('''
            party.snapshots[1].injurySeverity='HEAVY'
            local originalExit=_ManualExplorationPartyDomainLogic.ApplyForcedRoutExit
            _ManualExplorationPartyDomainLogic.ApplyForcedRoutExit=function(_,r,p)
                r.environment.bossEncounters.boss.contributionLedger.p.exited=true
                p.state='FORCED_ROUTED'
                return {ok=false,code='EXIT_WRITE_REJECTED'}
            end
            local result=shared:DetachParty(run,'p','boss','DEFEATED',false)
            assert(not result.ok and result.code=='EXIT_WRITE_REJECTED')
            assert(run.parties.p==party and run.environment.bossEncounters.boss==enc)
            assert(info.active and party.bossEngaged and party.state=='ACTIVE')
            assert(party.memberHpBp.hero==10000 and party.snapshots[1].injurySeverity=='HEAVY')
            assert(enc.contributionLedger.p.exited==nil and #enc.runtime.units==2)
            assert(run.processedCombatDefeatKeys==nil and run.resolvedCombatInjuries==nil)
            _ManualExplorationPartyDomainLogic.ApplyForcedRoutExit=originalExit
            assert(shared:DetachParty(run,'p','boss','DEFEATED',false).ok)
            assert(run.processedCombatDefeatKeys['shared-boss:boss:p']~=nil)
        ''')

    def test_timeout_failure_is_retried_after_terminal_simulation_without_advancing(self):
        self.h.lua.execute('''
            enc.limitTick=2400
            enc.runtime.units[2].hp=70;enc.runtime.units[2].alive=true
            -- 650449da9 releases a finished stream nobody reads; keep a replay reader to observe its cues.
            party.sharedBossReplayInstanceId='boss'
            local policy=run.combatDefeatPolicy
            run.combatDefeatPolicy={schemaVersion=999}
            shared:EndRound(run,enc,'TIME_LIMIT')
            assert(enc.state=='ENGAGED' and info.active and party.bossEngaged)
            assert(party.memberHpBp.hero==10000 and #enc.runtime.cues==0)
            run.combatDefeatPolicy=policy
            _HeadlessCombatLogic={AdvanceBattleTo=function() error('terminal fight advanced during retry') end}
            shared:AdvanceActiveCombats(run,1)
            assert(enc.state=='IDLE' and not info.active and not party.bossEngaged,
                'terminal timeout never retried its failed defeat transition')
            assert(enc.hp==321 and enc.runtime.currentTick==2400)
            assert(party.nodeId=='X' and party.memberHpBp.hero==7000)
            assert(#enc.runtime.cues==1 and enc.runtime.cues[1].type=='END')
        ''')

    def test_failed_wipe_sweep_retries_terminal_runtime_before_any_new_tick(self):
        self.h.lua.execute('''
            local policy=run.combatDefeatPolicy
            run.combatDefeatPolicy={schemaVersion=999}
            _HeadlessCombatLogic={AdvanceBattleTo=function() error('failed wipe advanced another tick') end}
            shared:AdvanceActiveCombats(run,1)
            assert(enc.state=='ENGAGED' and info.active and enc.participantDetachPending)
            assert(party.memberHpBp.hero==10000 and #enc.runtime.units==2)
            run.combatDefeatPolicy=policy
            shared:AdvanceActiveCombats(run,1)
            assert(enc.state=='IDLE' and not info.active and not party.bossEngaged)
            assert(enc.participantDetachPending==nil and enc.runtime.currentTick==2400)
            assert(party.nodeId=='X' and party.memberHpBp.hero==3000)
            assert(run.processedCombatDefeatKeys['shared-boss:boss:p']~=nil)
        ''')

    def test_pending_terminal_transition_survives_checkpoint_json_roundtrip(self):
        self.h.lua.execute('''
            local policy=run.combatDefeatPolicy
            run.combatDefeatPolicy={schemaVersion=999}
            _HeadlessCombatLogic={SimRuleVersion='test',AdvanceBattleTo=function()
                error('checkpoint recovery advanced terminal fight') end}
            shared:AdvanceActiveCombats(run,1)
            local checkpoint=_HttpService:JSONDecode(_HttpService:JSONEncode(shared:BuildCheckpoint(enc)))
            assert(checkpoint.participantDetachPending==true)
            assert(shared:RestoreCheckpoint(run,checkpoint).ok)
            run.combatDefeatPolicy=policy
            shared:AdvanceActiveCombats(run,1)
            local recovered=run.environment.bossEncounters.boss
            assert(recovered.state=='IDLE' and recovered.runtime.currentTick==2400 and recovered.hp==321)
            assert(not party.bossEngaged and party.memberHpBp.hero==3000)
            -- Released checkpoints have neither optional pending marker and retain normal decoding.
            checkpoint.participantDetachPending=nil;checkpoint.roundEndPending=nil
            assert(shared:RestoreCheckpoint(run,checkpoint).ok)
            assert(run.environment.bossEncounters.boss.participantDetachPending==nil)
        ''')

    def test_second_timeout_commit_failure_rolls_back_first_party_and_retries_once(self):
        self.h.lua.execute('''
            enc.runtime.units[2].hp=70;enc.runtime.units[2].alive=true
            local npc={partyId='npc',nodeId='B',lastNodeId='A',state='ACTIVE',bossEngaged=true,
                snapshots={{characterId='npcHero',injurySeverity='NONE',stats={vit=10,luck=10}}},
                memberHpBp={schemaVersion=2,npcHero=10000}}
            local npcInfo={active=true,state='ENGAGED',slotId=2,participationId='boss:npc'}
            run.parties.npc=npc;run.partyOrder[2]='npc';enc.participantsByParty.npc=npcInfo
            enc.slots[2]='boss:npc'
            table.insert(enc.runtime.units,{id='boss:npc:1',characterId='npcHero',team='PARTY',
                partyId='npc',participationId='boss:npc',hp=60,maxHp=100,alive=true})
            local commit=domain.CommitRegularCombatDefeatPlan
            domain.CommitRegularCombatDefeatPlan=function(self,r,p,plan)
                local result=commit(self,r,p,plan)
                if p.partyId=='npc' then return {ok=false,code='SECOND_COMMIT_REJECTED'} end
                return result
            end
            local result=shared:EndRound(run,enc,'TIME_LIMIT')
            assert(not result.ok and result.code=='SECOND_COMMIT_REJECTED')
            assert(run.parties.p==party and run.parties.npc==npc and enc.participantsByParty.npc==npcInfo)
            assert(info.active and npcInfo.active and party.bossEngaged and npc.bossEngaged)
            assert(party.nodeId=='B' and npc.nodeId=='B' and party.memberHpBp.hero==10000)
            assert(npc.memberHpBp.npcHero==10000 and run.processedCombatDefeatKeys==nil)
            assert(#enc.runtime.units==3 and #enc.runtime.cues==0 and enc.roundEndPending=='TIME_LIMIT')
            domain.CommitRegularCombatDefeatPlan=commit
            assert(shared:EndRound(run,enc,'TIME_LIMIT').ok)
            assert(not info.active and not npcInfo.active and enc.state=='IDLE')
            local count=0
            for key in pairs(run.processedCombatDefeatKeys) do if key~='schemaVersion' then count=count+1 end end
            assert(count==2 and #enc.runtime.cues==1)
            assert(shared:EndRound(run,enc,'TIME_LIMIT').ok and #enc.runtime.cues==1)
        ''')

    def test_simultaneous_wipes_choose_retreat_in_persisted_party_order(self):
        self.h.lua.execute('''
            run.parties.npc={partyId='npc',nodeId='B',lastNodeId='A',state='ACTIVE',bossEngaged=true,
                snapshots={{characterId='npcHero',injurySeverity='NONE',stats={vit=10,luck=10}}},
                memberHpBp={schemaVersion=2,npcHero=10000}}
            enc.participantsByParty.npc={active=true,state='ENGAGED',slotId=2,participationId='boss:npc'}
            enc.slots[2]='boss:npc'
            table.insert(enc.runtime.units,{id='boss:npc:1',characterId='npcHero',team='PARTY',
                partyId='npc',participationId='boss:npc',hp=0,maxHp=100,alive=false})
            -- Make the authoritative order differ from this VM's hash traversal, without assuming either order.
            local hashOrder={}
            for id in pairs(enc.participantsByParty) do table.insert(hashOrder,id) end
            run.partyOrder={hashOrder[2],hashOrder[1]}
            local committedOrder={}
            local commit=domain.CommitRegularCombatDefeatPlan
            domain.CommitRegularCombatDefeatPlan=function(self,r,p,plan)
                table.insert(committedOrder,p.partyId)
                return commit(self,r,p,plan)
            end
            assert(shared:SweepDeadParties(run,enc).ok)
            assert(committedOrder[1]==run.partyOrder[1] and committedOrder[2]==run.partyOrder[2],
                'simultaneous wipes used hash traversal instead of the persisted party order')
            assert(run.parties[run.partyOrder[1]].nodeId=='X')
            assert(run.parties[run.partyOrder[2]].nodeId~='X')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
