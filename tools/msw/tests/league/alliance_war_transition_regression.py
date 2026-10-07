"""Recruitment publishes only successfully simulated candidates.

Authored aggregate/war/seed methods use copied v2 records and data-backed policy
ports. An invalid boss-weight snapshot exercises the declared simulation error;
no native DB, live players, or Maker is used.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AllianceWarTransition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('AllianceAggregatePolicyLogic', 'AllianceWarSeedPolicyLogic', 'AllianceWarDomainLogic'):
            cls.h.load_class(name)
        def rows(name):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / name).open(encoding='utf-8-sig') as stream:
                return list(csv.DictReader(stream))
        cls.rules = {row['ruleId']: int(row['numberValue']) for row in rows('AllianceRuleData.csv')
                     if row['valueType']=='NUMBER'}
        cls.scoring = {row['ruleId']: int(row['numberValue']) for row in rows('AllianceWarScoringData.csv')}
        cls.objectives = [{key: (int(value) if key in ('difficultyMin', 'difficultyMax') else value)
                           for key, value in row.items()} for row in rows('AllianceWarObjectiveData.csv')
                          if row['enabled']=='true']

    def setUp(self):
        self.lua.globals().policyJson = json.dumps({'rules': self.rules, 'scoring': self.scoring, 'objectives': self.objectives})
        self.lua.execute('''
            local policies=_HttpService:JSONDecode(policyJson)
            scoring=policies.scoring
            _AllianceCatalogLogic={GetRuleInteger=function(_,key) return assert(policies.rules[key],key) end,
                GetWarScoringSnapshot=function() return _MasterDataValueLogic:CopyJsonSafe(scoring) end,
                GetWarObjectives=function() return _MasterDataValueLogic:CopyJsonSafe(policies.objectives) end,
                GetDefaultIdentityByCategory=function() return {} end,BuildDefaultIdentity=function() return {} end}
            _SystemTextCatalogLogic={Format=function() return 'Member' end}
            currentWeek=8
            _CalendarRuleCatalogLogic={GetUtcWeekIndex=function() return currentWeek end}
            _AsyncSnapshotLogic={ComputeSnapshotPower=function() return 90 end}
            DateTime={UtcNow={Elapsed=1000}}
            snapshot={snapshotFrozen=true,formationKind='RAID',combatants={}}
            for index=1,policies.rules.WAR_SNAPSHOT_COMBATANT_COUNT do
                snapshot.combatants[index]={power=10,attack=10,maxHp=100,magic=10,currentHpBp=10000,
                    stats={vit=1,int=1,sense=1,luck=1}}
            end
            alliance={schemaVersion=5,allianceId='A',ownerId='OLD',status='ACTIVE',treasury=100,
                members={OLD={publicId='M001',contribution=10},NEW={publicId='M002',contribution=20}}}
            _AllianceAggregatePolicyLogic:EnsureSchema(alliance)
            local party=_AllianceWarDomainLogic:BuildWarParty(alliance.members.OLD,snapshot)
            dispatch={schemaVersion=2,warId='W8',allianceId='A',seed=42,status='RECRUITING',
                routeNodes={},resourceOwners={['1']='M001'},createdAtUtcMs=10,updatedAtUtcMs=20,
                parties={party},partiesByMember={OLD='M001'},personalClaims={},
                personalScores={M001={total=123}},sharedScores={resource=10,boss=20,exploration=30,survival=40,cooperation=50},
                sharedScore=150,eventLog={{sequence=1,code='OLD_EVENT'}},eventSequence=1,
                unknownLegacy={keep=true}}
            alliance.warDispatches.W8=dispatch
            alliance.warOrder={'W8'}
            alliance.appliedOps['old-operation']=true
            function joinWar()
                return _AllianceWarDomainLogic:DispatchWarParty(alliance,'NEW',snapshot,'W8',1000,'new-dispatch')
            end
        ''')

    def test_failed_simulation_cannot_publish_partial_roster_scores_or_operation(self):
        before = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.lua.execute('''
            scoring.BOSS_DAMAGE_WEIGHT_PERCENT=0
            scoring.BOSS_TANK_WEIGHT_PERCENT=0
            scoring.BOSS_HEAL_WEIGHT_PERCENT=0
            local failed=joinWar()
            assert(not failed.ok and failed.code=='ALLIANCE_SCORING_INVALID',failed.code)
        ''')
        self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))
        self.lua.execute('scoring=_HttpService:JSONDecode(policyJson).scoring;assert(joinWar().ok)')
        saved = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.assertEqual(len(saved['warDispatches']['W8']['parties']), 2)
        self.assertTrue(saved['warDispatches']['W8']['unknownLegacy']['keep'])
        self.lua.execute('''
            alliance=_HttpService:JSONDecode(_HttpService:JSONEncode(alliance))
            assert(joinWar().duplicate)
        ''')
        self.assertEqual(saved, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))

    def test_failed_new_dispatch_does_not_leave_a_record_or_war_order_entry(self):
        self.lua.execute('alliance.warDispatches.W8=nil;alliance.warOrder={}')
        before = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.lua.execute('''
            scoring.BOSS_DAMAGE_WEIGHT_PERCENT=0
            scoring.BOSS_TANK_WEIGHT_PERCENT=0
            scoring.BOSS_HEAL_WEIGHT_PERCENT=0
            assert(not joinWar().ok)
        ''')
        self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))

    def test_legacy_paid_claim_locks_roster_before_version_replacement(self):
        self.lua.execute('''
            dispatch.schemaVersion=1
            dispatch.personalClaims.M001={operationId='old-paid-claim',reward=10,score=123}
        ''')
        before = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.lua.execute("local failed=joinWar();assert(not failed.ok and failed.code=='WAR_ROSTER_LOCKED',failed.code)")
        self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))

    def test_successful_new_dispatch_publishes_once_and_replays_after_reload(self):
        self.lua.execute('''
            alliance.warDispatches.W8=nil;alliance.warOrder={}
            local created=joinWar()
            assert(created.ok and not created.duplicate)
            assert(alliance.warDispatches.W8==created.dispatch)
            assert(#alliance.warOrder==1 and alliance.warOrder[1]=='W8')
            assert(created.dispatch.partiesByMember.NEW=='M002' and #created.dispatch.parties==1)
            assert(created.dispatch.status=='RECRUITING' and created.dispatch.sharedScore>0)
            assert(alliance.appliedOps['new-dispatch'] and alliance.appliedOps['old-operation'])
        ''')
        saved = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.lua.execute('''
            alliance=_HttpService:JSONDecode(_HttpService:JSONEncode(alliance))
            assert(joinWar().duplicate)
        ''')
        self.assertEqual(saved, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))

    def test_legacy_unclaimed_progress_is_not_replaced_and_still_can_be_claimed(self):
        self.lua.execute('dispatch.schemaVersion=1')
        before = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.lua.execute("local failed=joinWar();assert(not failed.ok and failed.code=='WAR_SCHEMA_UNSUPPORTED',failed.code)")
        self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))
        self.lua.execute('''
            alliance=_HttpService:JSONDecode(_HttpService:JSONEncode(alliance))
            currentWeek=9
            local claimed=_AllianceWarDomainLogic:ClaimWarResult(alliance.warDispatches.W8,'OLD',0,'claim-old',false)
            assert(claimed.ok and not claimed.duplicate and claimed.reward>0,claimed.code)
            assert(alliance.warDispatches.W8.seed==42 and alliance.warDispatches.W8.unknownLegacy.keep)
            assert(#alliance.warDispatches.W8.parties==1 and alliance.appliedOps['old-operation'])
        ''')
        saved = json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)'))
        self.lua.execute('''
            alliance=_HttpService:JSONDecode(_HttpService:JSONEncode(alliance))
            local replay=_AllianceWarDomainLogic:ClaimWarResult(alliance.warDispatches.W8,'OLD',0,'claim-old',false)
            assert(replay.ok and replay.duplicate)
        ''')
        self.assertEqual(saved, json.loads(self.lua.eval('_HttpService:JSONEncode(alliance)')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
