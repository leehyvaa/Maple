"""2026-10-17: cooperating with a second rival used to overwrite the squad's single allianceId, so the
first partner (pact still ACTIVE) turned into a stranger on the same node. Every step re-opened the
encounter, and COOPERATE hit FormEncounterAlliance's existing-record early return, repeating it."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AllianceRepeatEncounterRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('ExplorationRunQueryLogic', {'FindOtherPartyAtNode', 'AreAllied', 'IsSharedBossNode',
                                                       'HasBlockingPartyAtNode'})
        self.h.load_class('ManualExplorationEncounterDomainLogic', {'FormEncounterAlliance', 'UpdateAlliances'})
        self.lua.execute('''
            _ExplorationRunQueryLogic.IsSharedBossNode=function() return false end
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                return ({MANUAL_PARTY_PERCENT_CAP=100,START_MAX_SUPPLY_BASE=100,
                    MANUAL_ALLIANCE_ACTION_LIMIT=2,MANUAL_ALLIANCE_SUPPLY_GAIN=5})[key] end}
            _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,v) p.supply=v end}
            _AutoExplorationPartyIdentityLogic={IsChampionshipSharedRound=function() return false end}
            _ManualExplorationEncounterDomainLogic.ShareAllianceIntel=function() end
            local function squad(id) return {partyId=id,state='ACTIVE',nodeId='N1',allianceId='',supply=10,maxSupply=100} end
            run={playerPartyId='P01',partyOrder={'P01','P02','P03'},alliances={},turn=1,
                parties={P01=squad('P01'),P02=squad('P02'),P03=squad('P03')}}
        ''')

    def test_second_pact_keeps_the_first_partner_friendly(self):
        self.lua.execute('''
            local q=_ExplorationRunQueryLogic
            local e=_ManualExplorationEncounterDomainLogic
            local p,a,b=run.parties.P01,run.parties.P02,run.parties.P03
            e:FormEncounterAlliance(run,p,a)
            b.nodeId='N9'
            assert(q:FindOtherPartyAtNode(run,p)==nil)
            -- B walks in and the player cooperates again: the shown pact becomes P01:P03.
            b.nodeId='N1'
            e:FormEncounterAlliance(run,p,b)
            assert(p.allianceId=='A:P01:P03' and a.allianceId=='A:P01:P02')
            assert(run.alliances['A:P01:P02'].state=='ACTIVE')
            -- Before the fix this returned A, re-opening an encounter every step.
            assert(q:FindOtherPartyAtNode(run,p)==nil, 'the still-active first partner must stay friendly')
            assert(q:AreAllied(run,p,a) and q:AreAllied(run,a,p) and q:AreAllied(run,p,b))
            assert(not q:AreAllied(run,a,b), 'partners of the player are not allied with each other')
            assert(not q:HasBlockingPartyAtNode(run,p,'N1'))
            -- Re-agreeing with A only shows that pact again; no new supply gift or duration.
            local supply=p.supply
            e:FormEncounterAlliance(run,p,a)
            assert(p.allianceId=='A:P01:P02' and p.supply==supply)
            assert(run.alliances['A:P01:P02'].remainingPlayerActions==2)
        ''')

    def test_expiry_clears_only_the_pact_a_squad_still_shows(self):
        self.lua.execute('''
            local q=_ExplorationRunQueryLogic
            local e=_ManualExplorationEncounterDomainLogic
            local p,a,b=run.parties.P01,run.parties.P02,run.parties.P03
            e:FormEncounterAlliance(run,p,a)
            run.alliances['A:P01:P02'].remainingPlayerActions=1
            e:FormEncounterAlliance(run,p,b)
            e:UpdateAlliances(run,'P01')
            assert(run.alliances['A:P01:P02'].state=='EXPIRED')
            assert(p.allianceId=='A:P01:P03', 'expiring the old pact must not erase the newer one')
            assert(a.allianceId=='')
            assert(not q:AreAllied(run,p,a) and q:AreAllied(run,p,b))
            -- An expired partner on the node is a real encounter again.
            assert(q:FindOtherPartyAtNode(run,p)==a)
        ''')


class AllianceTwoSquadLimitRegression(unittest.TestCase):
    """2026-10-17: a pact holds two squads at most, and the AI never cooperates for the player's own squad
    (auto exploration) until cooperation is verified."""

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('RivalEncounterPolicyLogic', {'CanCooperateWithParty', 'IsAiCooperationOpen',
                                                        'SupportSelectEncounterActionFromScores',
                                                        'ClassifyPartyListKind'})
        self.h.load_class('ManualExplorationEncounterDomainLogic', {'ResolveEncounterChoice'})
        self.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectClientEncounter'})
        self.lua.execute('''
            local policy=_RivalEncounterPolicyLogic
            policy.MatchesPartyToken=function(_,party,token) return party.partyId==token end
            policy.PassesAvoidOverride=function() return false end
            _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(_,run,party)
                return party.partyId==run.playerPartyId end}
            _AutoExplorationPolicyCatalogLogic={GetEncounterActions=function() return {'ATTACK','COOPERATE','RETREAT'} end,
                GetInteger=function(_,key) return ({TRACE_SCORE_FLOOR=-1000000,TRACE_SCORE_CEILING=1000000,
                    ENCOUNTER_SCORE_TIE_WINDOW=5,ENCOUNTER_WEIGHT_FLOOR=1})[key] end}
            _DungeonExplorationRulesLogic={HashDeterministic=function() return 0 end}
            _ExplorationRuleCatalogLogic={GetInteger=function() return 0 end}
            _SystemTextCatalogLogic={Get=function(_,key) return key end}
            _PlayerRunStateClientProjectionSupportLogic.CopyClientSafe=function(_,v) return v end
            local function squad(id) return {partyId=id,state='ACTIVE',nodeId='N1',allianceId=''} end
            run={playerPartyId='P01',seed=1,turn=1,
                alliances={['A:P01:P02']={allianceId='A:P01:P02',state='ACTIVE',partyA='P01',partyB='P02'},
                    ['A:P03:P05']={allianceId='A:P03:P05',state='EXPIRED',partyA='P03',partyB='P05'}},
                parties={P01=squad('P01'),P02=squad('P02'),P03=squad('P03'),P04=squad('P04'),P05=squad('P05')}}
            run.parties.P01.allianceId='A:P01:P02';run.parties.P02.allianceId='A:P01:P02'
        ''')

    def test_a_pact_never_takes_a_third_squad(self):
        self.lua.execute('''
            local can=function(a,b) return _RivalEncounterPolicyLogic:CanCooperateWithParty(run,run.parties[a],run.parties[b]) end
            assert(can('P01','P02'), 'the same still-active pair may re-agree')
            assert(not can('P01','P03') and not can('P03','P01'), 'the player is already in a pact')
            assert(not can('P02','P04') and not can('P04','P02'), 'the partner is already in a pact')
            assert(not can('P03','P05'), 'an expired pair stays closed')
            assert(can('P03','P04'))
            run.alliances['A:P01:P02'].state='EXPIRED'
            assert(can('P01','P03'), 'an expired pact frees both squads')
        ''')

    def test_ai_never_picks_cooperation_for_the_player_squad(self):
        self.lua.execute('''
            local policy=_RivalEncounterPolicyLogic
            local context={scores={ATTACK=0,COOPERATE=1000,RETREAT=0},situation={retreatNeighborAvailable=true},powerRatio=100}
            run.alliances['A:P01:P02']=nil;run.parties.P01.allianceId='';run.parties.P02.allianceId=''
            local mine=policy:SupportSelectEncounterActionFromScores(run,run.parties.P01,run.parties.P03,context)
            assert(mine.action~='COOPERATE', 'auto must not cooperate for the player squad')
            for _,action in ipairs(mine.eligibleActions) do assert(action~='COOPERATE') end
            local rival=policy:SupportSelectEncounterActionFromScores(run,run.parties.P03,run.parties.P04,context)
            assert(rival.action=='COOPERATE', 'rival squads keep their cooperation rules')
            run.parties.P01.strategyPlan={cooperateTokens={'P03'},huntTokens={'P03'}}
            assert(policy:ClassifyPartyListKind(run,run.parties.P01,run.parties.P03)=='',
                'a cooperate-listed rival is neither cooperated with nor hunted')
            run.parties.P03.strategyPlan={cooperateTokens={'P04'}}
            assert(policy:ClassifyPartyListKind(run,run.parties.P03,run.parties.P04)=='COOPERATE')
            run.alliances['A:P04:P05']={allianceId='A:P04:P05',state='ACTIVE',partyA='P04',partyB='P05'}
            assert(policy:ClassifyPartyListKind(run,run.parties.P03,run.parties.P04)=='',
                'a listed rival already in another pact is not a cooperation target')
        ''')

    def test_cooperate_choice_is_not_offered_or_accepted_for_a_third_squad(self):
        self.lua.execute('''
            local p=run.parties.P01
            p.pendingEncounter={kind='SQUAD',otherPartyId='P03',rivalChoice='COOPERATE',detectionState='MUTUAL',
                retreatAvailable=true,cooperationAvailable=false}
            local stop=_ManualExplorationEncounterDomainLogic:ResolveEncounterChoice(run,p,'COOPERATE')
            assert(stop=='SQUAD_ENCOUNTER' and p.pendingEncounter.kind=='SQUAD')
            assert(run.alliances['A:P01:P03']==nil and p.allianceId=='A:P01:P02')
            local projection=_PlayerRunStateClientProjectionSupportLogic
            assert(projection:ProjectClientEncounter(p.pendingEncounter).cooperationAvailable==false)
            p.pendingEncounter.cooperationAvailable=nil
            assert(projection:ProjectClientEncounter(p.pendingEncounter).cooperationAvailable==true,
                'encounters saved before the field keep offering cooperation')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
