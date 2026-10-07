"""Verify accepted Champions roster repair preserves frozen source ownership."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/league"))
from champions_cross_instance_regression import NativeStorage, world


class ChampionsRosterRepairIdentity(unittest.TestCase):
    def setUp(self):
        self.db = NativeStorage()
        self.h = world(self.db, 1)
        self.lua = self.h.lua
        self.h.load_class("CombatFormulaLogic", {"ComputeMaxHp", "ComputeAttack", "ComputeMagic"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatFormulaData.csv").open(encoding="utf-8-sig") as stream:
            formula = {row["ruleId"]: int(row["numberValue"]) for row in csv.DictReader(stream)}
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv").open(encoding="utf-8-sig") as stream:
            runtime = {row["ruleId"]: int(row["integerValue"]) for row in csv.DictReader(stream) if row["valueType"] == "INTEGER"}
        self.lua.globals().formulaRules = self.lua.table_from(formula)
        self.lua.globals().combatRuntimeRules = self.lua.table_from(runtime)
        self.lua.execute("""
            DateTime.UtcNow.Elapsed=3000
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(_,key) return assert(formulaRules[key]) end}
            _CombatRuntimeCatalogLogic={GetInteger=function(_,key) return assert(combatRuntimeRules[key]) end}
            _SnapshotMatchCatalogLogic={GetRuleInteger=function() return 10000 end}
            _AppearanceCodeLogic={EnsureCode=function() return {schemaVersion=1} end}
            function repairedSeason()
                local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
                local reg=registration('U1')
                reg.schemaVersion=5
                for _, row in ipairs(reg.roster) do row.attack=nil end
                season.registrations.RU1=reg
                return season
            end
        """)

    def test_authorized_season_read_repairs_without_losing_any_registered_member(self):
        self.lua.execute("""
            local original=repairedSeason()
            assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',original).ok)
            local view=_EndgameApplicationLogic:GetSeason(owner)
            assert(view.ok,view.code)
            assert(#view.season.playerRegistration.rosterMemberIds==9)
            local saved=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            assert(saved.ok,saved.code)
            local reg=saved.season.registrations.RU1
            assert(reg.schemaVersion==6)
            for index,row in ipairs(reg.roster) do
                assert(row.sourceCharacterId=='U1C'..index,'repair lost registered source identity')
                assert(view.season.playerRegistration.rosterMemberIds[index]==row.sourceCharacterId)
            end
            local selected=_ChampionsRegistrationDomainLogic:PickStrongestAvailableMembers(reg,{},3)
            assert(#selected==3 and selected[1]=='U1C1')
            assert(_ChampionsMatchRosterDomainLogic:BuildPartyFromPlan(reg,
                {memberIds={'U1C1','U1C2','U1C3'},strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}})~=nil)
        """)
        writes = len(self.db.writes)
        self.lua.execute("""
            local again=_EndgameApplicationLogic:GetSeason(owner)
            assert(again.ok)
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            assert(loaded.ok)
            local repaired=_ChampionsLeagueLogic:EnsureSeasonSchema(loaded.season,'TEST')
            assert(repaired.ok and not repaired.changed,'repeated repair must be stable')
            for index,row in ipairs(loaded.season.registrations.RU1.roster) do
                assert(row.sourceCharacterId=='U1C'..index)
            end
        """)
        self.assertEqual(len(self.db.writes), writes, "stable read must not save another revision")

    def test_normal_registration_preserves_submitted_source_ids_and_values(self):
        self.lua.execute("""
            local combatants={}
            for index=1,9 do
                combatants[index]={characterId='U1C'..index,level=10,power=50,
                    maxHp=100,attack=10,magic=10,stats={str=10,agi=10,int=10,vit=10,sense=10,luck=10}}
            end
            local reg=_ChampionsLeagueLogic:BuildRegistration('U1','TRACK_A',combatants,3000)
            assert(reg~=nil and reg.rosterSize==9)
            for index,row in ipairs(reg.roster) do
                assert(row.sourceCharacterId=='U1C'..index)
                assert(row.characterId==reg.registrationId..':'..index)
                assert(row.maxHp==100 and row.attack==10 and row.power==50)
            end
            assert(_ChampionsMatchRosterDomainLogic:BuildPartyFromPlan(reg,
                {memberIds={'U1C1','U1C2','U1C3'},strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}})~=nil)
        """)

    def test_repair_preserves_roster_ownership_duplicate_and_heavy_injury_guards(self):
        self.lua.execute("""
            local season=repairedSeason()
            assert(_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST').ok)
            local reg=season.registrations.RU1
            local domain=_ChampionsMatchRosterDomainLogic
            assert(domain:BuildPartyFromPlan(reg,
                {memberIds={'U1C1','U1C2','U1C3'},strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}})~=nil)
            assert(domain:BuildPartyFromPlan(reg,
                {memberIds={'U2C1','U1C2','U1C3'},strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}})==nil)
            assert(domain:BuildPartyFromPlan(reg,
                {memberIds={'U1C1','U1C1','U1C3'},strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}})==nil)
            assert(domain:BuildPartyFromPlan(reg,
                {memberIds={'U1C1','U1C2','U1C3'},heavyInjuredIds={'U1C1'},strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}})==nil)
        """)


    def test_missing_derived_combat_values_are_rebuilt_from_frozen_stats(self):
        self.lua.execute("""
            local source={sourceCharacterId='U1C1',level=10,power=50,
                stats={str=10,agi=10,int=10,vit=10,sense=10,luck=10}}
            local row=_ChampionsRegistrationDomainLogic:NormalizePersistedCombatant(source,'RU1',1)
            assert(row.sourceCharacterId=='U1C1')
            assert(row.maxHp==math.max(1,_CombatFormulaLogic:ComputeMaxHp(row)),'missing HP must be derived')
            assert(row.attack==math.max(1,_CombatFormulaLogic:ComputeAttack(row)),'missing attack must be derived')
            assert(row.magic==math.max(1,_CombatFormulaLogic:ComputeMagic(row)),'missing magic must be derived')
            assert(row.maxHp>0 and row.attack>0 and row.magic>0)
            assert(source.maxHp==nil and source.attack==nil and source.magic==nil,'repair must not mutate its input')
        """)

    def test_sparse_round_selection_cannot_freeze_an_incomplete_party(self):
        self.lua.execute("""
            local reg=registration('U1')
            local members={'U1C1','U1C2','U1C3'}
            members[2]=nil
            assert(#members==3,'fixture must expose a length border after the hole')
            local plan={memberIds=members,strategyId='BOSS',
                strategyPlan={schemaVersion=1,strategyId='BOSS'}}
            assert(_ChampionsMatchRosterDomainLogic:BuildPartyFromPlan(reg,plan)==nil,
                'sparse selection became a one-member party')
            assert(members[1]=='U1C1' and members[2]==nil and members[3]=='U1C3')
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            season.registrations.RU1=reg
            season.leagueStates.TRACK_A.state='PRELIMINARY'
            local match=_ChampionsMatchDomainLogic:CreateMatch(season,'TRACK_A','PRELIMINARY',
                {{ownerToken='U1',registrationId='RU1',isFill=false}},3000)
            plan.matchId=match.matchId;plan.roundIndex=match.roundIndex
            local before=_HttpService:JSONEncode(season)
            local submitted=_ChampionsMatchDomainLogic:SubmitRound(season,'U1',plan,'hole-action',3000)
            assert(not submitted.ok and submitted.code=='CHAMPIONS_ROUND_PLAN_INVALID',submitted.code)
            assert(_HttpService:JSONEncode(season)==before,'invalid selection froze tournament state')
            assert(match.plans.U1==nil and reg.lastStrategyPlan==nil)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
