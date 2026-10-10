"""Focused regression coverage for character loyalty migration and expedition inputs.

Executes authored mLua method bodies through the local Lua harness. This is not
Maker compilation or runtime verification.
"""
import sys
import csv
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class CharacterLoyaltyRegressionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua

    def _domain(self):
        self.h.load_class(
            "CharacterMetaDomainSupportLogic", {"ClearRetiredLoyalty", "NormalizeCharacterLoyalty", "ProcessExpeditionMembers"}
        )
        # Archived careers move legacy per-promotion levels onto the continuous 1~50 scale once.
        self.h.load_class("CharacterDomainLogic", {"ConvertLegacyLevel"})
        self.lua.globals()._CharacterLifecycleCatalogLogic = self.lua.table_from(
            {"GetLevelCap": lambda _, promotion: 10 * (int(promotion) + 1)})
        return self.h.load_class(
            "CharacterMetaDomainLogic",
            {"PreserveRetiredCareer", "NormalizeCareerArchive", "BuildManualFacts", "BuildAutoFacts"},
        )

    def test_relationship_catalog_rejects_overflowed_cells_and_preserves_previous_publication(self):
        self.h.load_class('MasterDataValueLogic', {'IsInteger'})
        self.h.load_class('CharacterRelationshipCatalogLogic', {'EnsureLoaded'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CharacterRelationshipRuleData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            entries = list(csv.DictReader(source))
        data = self.lua.table_from({'GetRowCount': lambda _: len(entries),
            'GetCell': lambda _, i, column: entries[i-1].get(column, '')})
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, name: data})
        catalog = self.lua.globals()._CharacterRelationshipCatalogLogic
        self.assertTrue(catalog.EnsureLoaded(catalog))
        published = catalog.Numbers
        self.assertEqual(64, published['PROCESSED_RUN_HISTORY_LIMIT'])
        for row in entries:
            if row['ruleId'] in ('IDEMPOTENCY_HISTORY_LIMIT', 'PROCESSED_RUN_HISTORY_LIMIT',
                                'VETERAN_EXPEDITION_COUNT', 'VICTORY_RETAINED_BP'):
                with self.subTest(rule=row['ruleId']):
                    original = row['numberValue']
                    try:
                        row['numberValue'] = '1e309'
                        catalog.IsReady = False
                        self.assertFalse(catalog.EnsureLoaded(catalog), 'overflowed rule published')
                        self.assertEqual(64, catalog.Numbers['PROCESSED_RUN_HISTORY_LIMIT'])
                        self.assertEqual(10, catalog.Numbers['VETERAN_EXPEDITION_COUNT'])
                        self.assertFalse(catalog.IsReady)
                    finally:
                        row['numberValue'] = original
        self.assertTrue(catalog.EnsureLoaded(catalog))

    def test_retirement_archive_discards_current_loyalty(self):
        domain = self._domain()
        meta = self.lua.table_from(
            {
                "retiredCareers": {
                    "schemaVersion": 1,
                    "entries": {"schemaVersion": 1},
                    "order": ["__ORDER_SENTINEL__"],
                }
            },
            recursive=True,
        )
        character = self.lua.table_from(
            {"characterId": "C1", "displayName": "C1", "career": {"expeditionCount": 7}, "loyalty": 42},
            recursive=True,
        )

        self.assertTrue(domain.PreserveRetiredCareer(domain, meta, character, 1234))
        self.assertIsNone(meta["retiredCareers"]["entries"]["C1"]["loyalty"])
        self.assertEqual(42, character["loyalty"])
        self.assertEqual(7, meta["retiredCareers"]["entries"]["C1"]["career"]["expeditionCount"])

    def test_legacy_hall_of_fame_discards_favorability_points(self):
        domain = self._domain()
        meta = self.lua.table_from(
            {
                "retiredCareers": {
                    "schemaVersion": 1,
                    "entries": {"schemaVersion": 1},
                    "order": ["__ORDER_SENTINEL__"],
                },
                "hallOfFame": {
                    "order": ["C2"],
                    "entries": {
                        "C2": {
                            "characterId": "C2",
                            "displayName": "C2",
                            "career": {"expeditionCount": 9},
                            "favorability": {"points": 73, "level": 4},
                        }
                    },
                },
            },
            recursive=True,
        )

        self.assertTrue(domain.NormalizeCareerArchive(domain, meta))
        saved = meta["retiredCareers"]["entries"]["C2"]
        self.assertIsNone(saved["loyalty"])
        self.assertEqual(9, saved["career"]["expeditionCount"])
        self.assertIsNone(saved["favorability"])

    def test_retirement_record_cleans_existing_archive_loyalty(self):
        domain = self._domain()
        meta = self.lua.table_from(
            {
                "retiredCareers": {
                    "schemaVersion": 1,
                    "entries": {
                        "schemaVersion": 1,
                        "C3": {"characterId": "C3", "career": {"expeditionCount": 4}, "loyalty": 0},
                    },
                    "order": ["__ORDER_SENTINEL__", "C3"],
                }
            },
            recursive=True,
        )
        retirement_record = self.lua.table_from(
            {"characterId": "C3", "career": {"expeditionCount": 4}, "loyalty": 55}, recursive=True
        )

        self.assertTrue(domain.PreserveRetiredCareer(domain, meta, retirement_record, 9000))
        self.assertIsNone(meta["retiredCareers"]["entries"]["C3"]["loyalty"])
        self.assertFalse(domain.PreserveRetiredCareer(domain, meta, retirement_record, 9000))

    def test_loyalty_gain_is_fixed_and_capped(self):
        support = self.h.load_class(
            "CharacterMetaDomainSupportLogic", {"ClearRetiredLoyalty", "NormalizeCharacterLoyalty", "ProcessExpeditionMembers"}
        )
        self.lua.execute(
            """
            _CharacterRelationshipCatalogLogic = {
                GetInteger = function(self, key)
                    if key == 'EXPEDITION_LOYALTY_POINTS' then return 1 end
                    if key == 'LOYALTY_MAX_POINTS' then return 100 end
                    if key == 'VETERAN_EXPEDITION_COUNT' then return 10 end
                    error('unexpected key ' .. tostring(key))
                end
            }
            """
        )
        member = self.lua.table_from(
            {
                "level": 1,
                "promotion": 0,
                "loyalty": 99,
                "career": {
                    "expeditionCount": 0,
                    "victoryCount": 0,
                    "bossWins": 0,
                    "monsterKills": 0,
                    "resourceClears": 0,
                    "maxLevel": 1,
                    "maxPromotion": 0,
                    "milestones": {"schemaVersion": 1},
                },
            },
            recursive=True,
        )
        members = self.lua.table_from([member])

        support.ProcessExpeditionMembers(
            support,
            self.lua.table_from({"runId": "R1", "victory": True, "bossWin": True}),
            members,
        )
        self.assertEqual(100, member["loyalty"])
        support.ProcessExpeditionMembers(
            support,
            self.lua.table_from({"runId": "R2", "victory": False, "bossWin": False}),
            members,
        )
        self.assertEqual(100, member["loyalty"])

    def test_one_expedition_updates_each_present_member_once_and_replays_after_reload(self):
        self.h.load_class('CharacterMetaDomainSupportLogic', {'BuildProcessExpedition', 'ProcessExpeditionMembers'})
        self.h.load_class('CharacterMetaDomainPolicyLogic', {'MarkRunProcessed'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CharacterRelationshipRuleData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            rules = {row['ruleId']: int(row['numberValue']) for row in csv.DictReader(source) if row['numberValue']}
        self.lua.globals()._CharacterRelationshipCatalogLogic = self.lua.table_from({
            'GetInteger': lambda _, key: rules[key]})
        self.lua.globals().sameLogicalCareerJson = lambda left, right: json.loads(left) == json.loads(right)
        self.lua.execute('''
            local function member(id)
                return {characterId=id,level=5,promotion=0,loyalty=5,ownedUnknown=41,
                    career={expeditionCount=10,victoryCount=1,bossWins=2,monsterKills=14,resourceClears=20,
                        maxLevel=5,maxPromotion=0,milestones={schemaVersion=1}}}
            end
            local data={schemaVersion=2,dataVersion=7,characters={member('C1'),member('C2')},
                characterMeta={processedRuns={schemaVersion=1,['old-run']=true},
                    processedRunOrder={'__ORDER_SENTINEL__','old-run'},ownedUnknown=23}}
            local facts={runId='one-run',dungeonId='held-dungeon',victory=true,bossWin=true,
                monsterWins=3,resourceClears=4,completedAtUtcMs=1234,
                memberIds={'C1','missing-old-member','C1','C2','C1','C2'}}
            local factsBefore=_HttpService:JSONEncode(facts)
            local support=_CharacterMetaDomainSupportLogic
            local result=support:BuildProcessExpedition(data,facts)
            assert(result.ok and result.changed)
            for _,c in ipairs(data.characters) do
                assert(c.loyalty==6, 'one expedition gave duplicate loyalty')
                assert(c.career.expeditionCount==11 and c.career.victoryCount==2 and c.career.bossWins==3)
                assert(c.career.monsterKills==17 and c.career.resourceClears==24)
                assert(c.career.lastRunId=='one-run' and c.career.lastCompletedAtUtcMs==1234)
                assert(c.ownedUnknown==41 and c.career.milestones.VETERAN_10==true)
            end
            assert(_HttpService:JSONEncode(facts)==factsBefore)
            assert(data.characterMeta.processedRuns['old-run']==true
                and data.characterMeta.processedRuns['one-run']==true and data.characterMeta.ownedUnknown==23)
            assert(#data.characterMeta.processedRunOrder==3 and data.dataVersion==7)
            local saved=_HttpService:JSONEncode(data)
            local restored=_HttpService:JSONDecode(saved)
            local restoredBefore=_HttpService:JSONEncode(restored)
            local duplicate=support:BuildProcessExpedition(restored,facts)
            assert(not duplicate.ok and duplicate.code=='ALREADY_PROCESSED')
            assert(_HttpService:JSONEncode(restored)==restoredBefore)
            assert(sameLogicalCareerJson(_HttpService:JSONEncode(restored),saved))
        ''')

    def test_partial_career_backfill_reports_each_write_and_is_stable_after_reload(self):
        self.h.load_class('CharacterMetaDomainSupportLogic', {
            'NormalizeCharacterCareerAndLoyalty', 'NormalizeCharacterLoyalty', 'ClearRetiredLoyalty'})
        self.lua.globals().sameLogicalCareerJson = lambda left, right: json.loads(left) == json.loads(right)
        self.lua.execute('''
            local support=_CharacterMetaDomainSupportLogic
            local complete={schemaVersion=1,expeditionCount=17,victoryCount=9,bossWins=3,
                monsterKills=41,resourceClears=23,maxLevel=15,maxPromotion=2,
                milestones={schemaVersion=1,FIRST_EXPEDITION=true},lastRunId='retained-run',ownedUnknown=55}
            for _,key in ipairs({'schemaVersion','expeditionCount','victoryCount','bossWins',
                'monsterKills','resourceClears','milestones'}) do
                local member={characterId='C1',level=12,promotion=1,loyalty=37,
                    career=_HttpService:JSONDecode(_HttpService:JSONEncode(complete)),ownedUnknown=67}
                member.career[key]=nil
                assert(support:NormalizeCharacterCareerAndLoyalty(member),
                    'career backfill hid its write: '..key)
                assert(member.career[key]~=nil and member.career.maxLevel==15
                    and member.career.maxPromotion==2 and member.career.lastRunId=='retained-run'
                    and member.career.ownedUnknown==55 and member.ownedUnknown==67 and member.loyalty==37)
                for savedKey,value in pairs(complete) do
                    if savedKey~=key and type(value)~='table' then assert(member.career[savedKey]==value) end
                end
                local saved=_HttpService:JSONEncode(member)
                local restored=_HttpService:JSONDecode(saved)
                assert(not support:NormalizeCharacterCareerAndLoyalty(restored))
                assert(sameLogicalCareerJson(_HttpService:JSONEncode(restored),saved))
            end
            local fresh={level=12,promotion=1,loyalty=37}
            assert(support:NormalizeCharacterCareerAndLoyalty(fresh))
            assert(fresh.career.maxLevel==12 and fresh.career.maxPromotion==1
                and fresh.career.lastRunId=='' and fresh.career.lastCompletedAtUtcMs==0)
            assert(not support:NormalizeCharacterCareerAndLoyalty(fresh))
        ''')

    def test_public_run_receipt_adapter_matches_policy_retention_and_reload(self):
        self.h.load_class('CharacterMetaDomainLogic', {'MarkRunProcessed'})
        self.h.load_class('CharacterMetaDomainPolicyLogic', {'MarkRunProcessed'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CharacterRelationshipRuleData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            rules = {row['ruleId']: int(row['numberValue']) for row in csv.DictReader(source) if row['numberValue']}
        self.lua.globals()._CharacterRelationshipCatalogLogic = self.lua.table_from({
            'GetInteger': lambda _, key: rules[key]})
        self.lua.globals().sameLogicalCareerJson = lambda left, right: json.loads(left) == json.loads(right)
        self.lua.execute('''
            for _,count in ipairs({0,63,64,68}) do
                local seed={processedRuns={schemaVersion=1},processedRunOrder={'__ORDER_SENTINEL__'},
                    ownedUnknown=41}
                for i=1,count do
                    seed.processedRuns['run-'..i]=true
                    table.insert(seed.processedRunOrder,'run-'..i)
                end
                local direct=_HttpService:JSONDecode(_HttpService:JSONEncode(seed))
                local adapter=_HttpService:JSONDecode(_HttpService:JSONEncode(seed))
                _CharacterMetaDomainPolicyLogic:MarkRunProcessed(direct,'new-run')
                _CharacterMetaDomainLogic:MarkRunProcessed(adapter,'new-run')
                assert(sameLogicalCareerJson(_HttpService:JSONEncode(direct),_HttpService:JSONEncode(adapter)))
                assert(#adapter.processedRunOrder==math.min(count+2,65))
                assert(adapter.processedRuns['new-run']==true and adapter.ownedUnknown==41)
                assert(adapter.processedRunOrder[1]=='__ORDER_SENTINEL__' and adapter.processedRuns.schemaVersion==1)
                if count>=64 then
                    assert(adapter.processedRuns['run-1']==nil)
                    assert(adapter.processedRuns['run-'..count]==true)
                end
                local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(adapter))
                assert(restored.processedRuns['new-run']==true and restored.ownedUnknown==41)
                assert(restored.processedRunOrder[#restored.processedRunOrder]=='new-run')
            end
        ''')

    def test_retired_normalization_removes_fields_without_recreating_zero(self):
        self.h.load_class("CharacterMetaDomainSupportLogic")
        self.lua.execute("""
            local support = _CharacterMetaDomainSupportLogic
            local retired = { retired=true, loyalty=42, favorability={points=73} }
            assert(support:NormalizeCharacterLoyalty(retired))
            assert(retired.loyalty==nil and retired.favorability==nil)
            assert(not support:NormalizeCharacterLoyalty(retired))
            local active = { favorability={points=37} }
            assert(support:NormalizeCharacterLoyalty(active))
            assert(active.loyalty==37 and active.favorability==nil)
            assert(not support:NormalizeCharacterLoyalty(active))
        """)

    def test_snapshot_capture_and_refresh_omit_loyalty_without_mutating_active_member(self):
        self.h.load_class("CharacterMetaDomainSupportLogic")
        self.h.load_class("CharacterMetaDomainLogic", {
            "CaptureRetirementSnapshots", "PrepareRetirementSnapshot", "FindCharacter",
        })
        self.lua.execute("""
            local domain = _CharacterMetaDomainLogic
            local member = {characterId='C1', loyalty=42, favorability={points=73}, career={expeditionCount=9}}
            local data = {characters={member}, characterMeta={retirementSnapshots={}}}
            local pending = {lifecycle={jobs={J1={kind='RETIRE',state='READY',characterId='C1'}}}}
            domain.NormalizeMeta=function(self,value) return {meta=value.characterMeta,changed=false} end
            assert(domain:CaptureRetirementSnapshots(data,pending))
            local snapshot=data.characterMeta.retirementSnapshots.J1
            assert(snapshot.loyalty==nil and snapshot.favorability==nil and snapshot.career.expeditionCount==9)
            assert(member.loyalty==42 and member.favorability.points==73)
            member.career.expeditionCount=10
            assert(domain:PrepareRetirementSnapshot(data,pending,'J1','owner').ok)
            snapshot=data.characterMeta.retirementSnapshots.J1
            assert(snapshot.loyalty==nil and snapshot.favorability==nil and snapshot.career.expeditionCount==10)
            assert(member.loyalty==42)
        """)

    def test_existing_archive_and_pending_snapshot_cleanup_is_idempotent(self):
        self.h.load_class("CharacterMetaDomainSupportLogic")
        self.h.load_class("CharacterMetaDomainLogic", {"NormalizeMeta"})
        self.lua.execute("""
            _CharacterGenerationCatalogLogic={GetRosterBaseCapacity=function() return 10 end,
                GetRosterMaxExtraSlots=function() return 10 end}
            local domain=_CharacterMetaDomainLogic
            domain.EnsureCharacterMetaEnvelope=function(self,data) return {meta=data.characterMeta,changed=false} end
            domain.DeduplicateGeneratedNames=function() return false end
            local data={characters={},characterMeta={retiredCareers={entries={
                old={loyalty=55,career={expeditionCount=12}}}},retirementSnapshots={
                pending={favorability={points=73},retired=false,career={expeditionCount=4}}}}}
            assert(domain:NormalizeMeta(data,'owner').changed)
            assert(not domain:NormalizeMeta(data,'owner').changed)
            assert(data.characterMeta.retiredCareers.entries.old.loyalty==nil)
            assert(data.characterMeta.retirementSnapshots.pending.loyalty==nil)
            assert(data.characterMeta.retirementSnapshots.pending.favorability==nil)
            assert(data.characterMeta.retiredCareers.entries.old.career.expeditionCount==12)
        """)

    def test_instructor_conversion_and_legacy_facility_cleanup_have_no_loyalty(self):
        self.h.load_class("FacilityJobDomainLogic", {"ClaimJob_HandleRetire", "CountActiveMembers"})
        self.h.load_class("FacilityStatePolicyLogic", {"NormalizeState"})
        self.lua.execute("""
            _CharacterLifecycleCatalogLogic={NormalizeRetirementRewardKind=function() return 'INSTRUCTOR' end}
            _FacilityTrainingPolicyLogic={BuildRetirementReward=function() return {ok=true,facilityPoints=10,growthScore=20,kind='INSTRUCTOR',schemaVersion=1} end,
                FindInstructorTendencies=function() return {'STR'} end,GetInstructorGrade=function() return 'NORMAL' end}
            -- The synthetic inherited id has no monster alias; catalog migration is outside this loyalty case.
            _MonsterSkillCatalogLogic={Get=function(self,id) assert(id=='skill'); return nil end}
            local state={assignments={},instructors={},retired={},retirementRewardTotals={instructorClaims=0}}
            local member={characterId='C1',loyalty=42,favorability={points=73},ability=60}
            local characters={C1=member,C2={characterId='C2'},C3={characterId='C3'},C4={characterId='C4'}}
            assert(_FacilityJobDomainLogic:ClaimJob_HandleRetire(state,characters,member,{legacySkillId='skill',retirementRewardKind='INSTRUCTOR'},1234).ok)
            assert(characters.C1==nil and member.retired and member.loyalty==nil and member.favorability==nil)
            local instructor=state.instructors.INST_C1
            assert(instructor.sourceCharacterId=='C1' and instructor.loyalty==nil and instructor.favorability==nil)
            instructor.loyalty=42
            state.retirementRecords={C2={favorability={points=73},recordPoints=9}}
            local policy=_FacilityStatePolicyLogic
            policy.NormalizeState_AppliedOps=function() end
            policy.NormalizeState_ScoutSlots=function() end
            policy.IsScoutPreference=function() return true end
            policy:NormalizeState(state)
            policy:NormalizeState(state)
            assert(instructor.loyalty==nil and state.retirementRecords.C2.favorability==nil)
            assert(state.retirementRecords.C2.recordPoints==9)
        """)

    def test_loyalty_facts_only_come_from_claimed_or_settled_runs(self):
        domain = self._domain()
        self.lua.execute(
            """
            _CharacterRelationshipCatalogLogic = {
                GetInteger = function(self, key)
                    if key == 'VICTORY_RETAINED_BP' then return 5000 end
                    error('unexpected key ' .. tostring(key))
                end
            }
            """
        )
        manual = self.lua.table_from(
            {
                "state": "ACTIVE",
                "run": {
                    "runId": "M1",
                    "memberIds": ["A", "B"],
                    "manual": {"playerPartyId": "P01", "parties": {"P01": {"state": "FINISHED"}}},
                },
            },
            recursive=True,
        )
        self.assertIsNone(domain.BuildManualFacts(domain, manual))
        manual["state"] = "CLAIMED"
        manual_facts = domain.BuildManualFacts(domain, manual)
        self.assertEqual("M1", manual_facts["runId"])
        self.assertEqual("A", manual_facts["memberIds"][1])

        auto = self.lua.table_from(
            {
                "jobId": "A1",
                "state": "READY",
                "result": {"replay": {"playerPartyId": "P01", "memberIds": ["C"], "parties": {"P01": {}}}},
            },
            recursive=True,
        )
        self.assertIsNone(domain.BuildAutoFacts(domain, auto))
        auto["state"] = "SETTLEMENT"
        auto_facts = domain.BuildAutoFacts(domain, auto)
        self.assertEqual("A1", auto_facts["runId"])
        self.assertEqual("C", auto_facts["memberIds"][1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
