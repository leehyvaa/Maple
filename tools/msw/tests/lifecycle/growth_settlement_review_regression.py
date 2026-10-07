"""Focused server-path regressions found during the growth/settlement review.

Executes authored mLua method bodies through the local Lua harness. This is not
Maker compilation or runtime verification.
"""
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class GrowthSettlementReviewRegressionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua

    def test_skill_choice_refund_failure_aborts_character_choice(self):
        """A failed mastery refund must not commit the skill replacement."""
        self.h.load_class(
            "GrowthApplicationLogic",
            {"Result", "FindCharacterInData", "ResolveSkillChoice"},
        )
        self.lua.execute(
            """
            local app = _GrowthApplicationLogic
            local characterData = {
                dataVersion = 7,
                operationLedger = {schemaVersion = 1},
                characters = {{characterId = 'C1'}}
            }
            local characterComponent = {
                PayloadJson = 'characters-before',
                CreateWorkingCopy = function(self) return characterData end,
                ReplaceData = function(self, data) self.replaced = data end
            }
            local inventory = {
                PayloadJson = 'inventory-before',
                GetData = function(self) return {dataVersion = 11} end,
                AddStackableOnce = function(self, operationId, itemId, amount, expectedVersion)
                    self.creditCalls = (self.creditCalls or 0) + 1
                    return {ok = false, code = 'VERSION_CONFLICT', mutated = false, version = 12}
                end
            }
            local manager = {BuildClientSnapshotJson = function(self) return '{}' end}
            local owner = {
                GetComponent = function(self, name)
                    if name == 'script.CharacterDataComponent' then return characterComponent end
                    if name == 'script.PlayerInventoryComponent' then return inventory end
                    if name == 'script.PlayerDBManagerComponent' then return manager end
                    return nil
                end
            }

            _CharacterPersistencePolicyLogic = {
                NormalizeOperationLedger = function(self, data) end,
                HasOperation = function(self, data, operationId) return false end,
                MarkOperation = function(self, data, operationId) data.markedOperation = operationId end,
                NormalizeResolvedOffers = function(self, data) data.normalizedOffers = true end
            }
            _SkillLoadoutPolicyLogic = {
                BuildCharacterContext = function(self, character) return {weaponDamageType = ''} end
            }
            _SkillMasteryProgressPolicyLogic = {
                GetStoneItemId = function(self) return 'mastery_stone' end
            }
            _GrowthChoiceLogic = {
                ResolveSkillChoice = function(self, character, offerId, selectedSkillId, replaceSlot, fragmentOther)
                    character.skillSlots = {slot1 = selectedSkillId}
                    return {ok = true, code = 'OK', duplicate = false, mutated = true, masteryRefundStones = 3}
                end
            }
            _PersistenceDomainRegistryLogic = {CharactersKey = 'Characters', InventoryKey = 'Inventory'}
            _PersistenceUnitOfWorkLogic = {
                Begin = function(self, actualOwner, participants)
                    return {ok = true, owner = actualOwner, participants = participants}
                end,
                Rollback = function(self, unitOfWork)
                    _reviewRollbackCount = (_reviewRollbackCount or 0) + 1
                    return {ok = true}
                end,
                Commit = function(self, unitOfWork, options)
                    _reviewCommitCount = (_reviewCommitCount or 0) + 1
                    return {ok = true, mutated = true}
                end
            }
            app.AttachEquipmentContext = function(self, actualOwner, character) return nil end
            _reviewRollbackCount = 0
            _reviewCommitCount = 0
            _reviewResult = app:ResolveSkillChoice(owner, 'C1', 'offer-1', 'skill-new', 'slot1', false, 'action-1')
            _reviewCharacterComponent = characterComponent
            _reviewInventory = inventory
            _reviewCharacterData = characterData
            """
        )

        result = self.lua.globals()["_reviewResult"]
        component = self.lua.globals()["_reviewCharacterComponent"]
        inventory = self.lua.globals()["_reviewInventory"]
        data = self.lua.globals()["_reviewCharacterData"]
        self.assertFalse(result["ok"])
        self.assertEqual("VERSION_CONFLICT", result["code"])
        self.assertEqual(1, self.lua.globals()["_reviewRollbackCount"])
        self.assertEqual(0, self.lua.globals()["_reviewCommitCount"])
        self.assertIsNone(component["replaced"])
        self.assertIsNone(data["markedOperation"])
        self.assertEqual(1, inventory["creditCalls"])

    def test_regular_member_shape_rejects_equal_length_and_key_count_with_holes(self):
        self.h.load_class('SquadDataComponent', {'ValidateRegularMemberIds'})
        self.h.load_class('CoreSchemaLogic', {'IsDenseArray', 'IsFiniteInteger'})
        self.lua.execute('''
            _SquadRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetInteger=function(self,key) assert(key=='REGULAR_MEMBER_MAX');return 3 end}
            local members={'C1','C2','C3','C4'}
            members[1000]='owned-C5';members[2]=nil;members[4]=nil
            local count=0;for _ in pairs(members) do count=count+1 end
            assert(#members==3 and count==3, 'fixture must reproduce the length/count false positive')
            assert(not _SquadDataComponent:ValidateRegularMemberIds(members),
                'sparse member indices were accepted as three complete members')
            assert(members[1]=='C1' and members[3]=='C3' and members[1000]=='owned-C5')
            for _,valid in ipairs({{}, {'C1'}, {'C1','C2'}, {'C1','C2','C3'}}) do
                assert(_SquadDataComponent:ValidateRegularMemberIds(valid))
            end
            assert(_SquadDataComponent:ValidateRegularMemberIds(nil))
            for _,bad in ipairs({{'C1','C1'}, {'C1',''}, {'C1',false}, {'C1','C2','C3','C4'},
                {['1']='C1'}, {[0]='C1'}, {[1.5]='C1'}, {'C1',unknown='C2'}}) do
                assert(not _SquadDataComponent:ValidateRegularMemberIds(bad))
            end
        ''')

    def test_special_formation_queries_normalize_detached_views_without_cache_writes(self):
        self.h.load_class('SquadDataComponent', {'Hydrate', 'RestorePayload', 'GetData',
            'CreateWorkingCopy', 'GetSpecialFormation'})
        self.h.load_class('SpecialFormationRulesLogic')
        self.lua.execute('''
            _SquadRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetInteger=function(self,key) return key=='LEAGUE_MEMBER_REQUIRED' and 3 or 4 end}
            local component=_SquadDataComponent
            for _,legacy in ipairs({
                {schemaVersion=1,dataVersion=7,ownedUnknown=41,squads={},activeSquadId='squad-01'},
                {schemaVersion=1,dataVersion=7,ownedUnknown=41,squads={},activeSquadId='squad-01',
                    specialFormations={schemaVersion=1,CHAMPIONS={schemaVersion=1,version=8,
                        memberIds={'C1','C2','C3','C4'},ownedUnknown=55}}}
            }) do
                component:Hydrate(_HttpService:JSONEncode(legacy))
                local before=component.PayloadJson
                local cached=component:GetData()
                local cachedBefore=_HttpService:JSONEncode(cached)
                local formation=component:GetSpecialFormation('CHAMPIONS_A')
                assert(formation and formation.schemaVersion==2 and formation.formationKind=='CHAMPIONS_A')
                if legacy.specialFormations then
                    assert(formation.version==8 and formation.memberIds[4]=='C4' and formation.ownedUnknown==55)
                end
                assert(component.PayloadJson==before and component:GetData().dataVersion==7)
                assert(_HttpService:JSONEncode(cached)==cachedBefore,
                    'formation query changed the authoritative decoded cache')
                formation.version=999
                local again=component:GetSpecialFormation('CHAMPIONS_A')
                assert(again.version~=999)
                assert(_HttpService:JSONEncode(cached)==cachedBefore)
            end
        ''')

    def test_special_schema_preflight_preserves_future_headers_before_any_backfill(self):
        self.h.load_class('SpecialFormationRulesLogic')
        self.h.load_class('SquadDataComponent', {'Hydrate', 'RestorePayload', 'CreateWorkingCopy',
            'MigrateToCurrent', 'SupportMigrateRegularSquads'})
        self.lua.execute('''
            _SquadRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetInteger=function(self,key)
                    if key=='REGULAR_SQUAD_COUNT' then return 1 end
                    return key=='SPECIAL_MEMBER_REQUIRED' and 4 or 3 end,
                NormalizePersistedSquadId=function(self,id) return id end}
            local policy=_SpecialFormationRulesLogic
            for _,key in ipairs({'root','RAID','LEAGUE','CHAMPIONS','CHAMPIONS_A','CHAMPIONS_B'}) do
                local data={schemaVersion=1,dataVersion=7,ownedUnknown=41,activeSquadId='squad-01',
                    squads={{squadId='squad-01',version=3,memberIds={'C1','C2','C3'}}},
                    specialFormations={schemaVersion=1,ownedUnknown=55}}
                if key=='root' then data.specialFormations.schemaVersion=3
                else data.specialFormations[key]={schemaVersion=3,version=9,ownedUnknown=67,
                    memberIds=key=='LEAGUE' and {'C1','C2','C3'} or {'C1','C2','C3','C4'}} end
                local before=_HttpService:JSONEncode(data)
                local result=policy:EnsureSchema(data)
                assert(not result.ok and result.code=='SQUAD_SPECIAL_SCHEMA_UNSUPPORTED',
                    'future formation header was rewritten: '..key)
                assert(_HttpService:JSONEncode(data)==before and data.dataVersion==7)
                local component=_SquadDataComponent
                component:Hydrate(before)
                local migration=component:MigrateToCurrent()
                assert(not migration.ok and migration.code=='SQUAD_SPECIAL_SCHEMA_UNSUPPORTED')
                assert(component.PayloadJson==before, 'failed squad migration published a repaired draft')
            end
            for _,version in ipairs({0,1,2}) do
                local data={schemaVersion=1,dataVersion=7,specialFormations={schemaVersion=version,
                    CHAMPIONS={schemaVersion=version,version=9,ownedUnknown=67,
                        memberIds={'C1','C2','C3','C4'}}}}
                assert(policy:EnsureSchema(data).ok)
                assert(data.specialFormations.CHAMPIONS==nil)
                local kept=data.specialFormations.CHAMPIONS_A
                assert(kept.schemaVersion==2 and kept.version==9 and kept.ownedUnknown==67
                    and kept.memberIds[4]=='C4')
                local saved=_HttpService:JSONEncode(data)
                local loaded=_HttpService:JSONDecode(saved)
                assert(not policy:EnsureSchema(loaded).changed)
                assert(loaded.specialFormations.CHAMPIONS_A.version==9
                    and loaded.specialFormations.CHAMPIONS_A.ownedUnknown==67)
            end
            local missing={schemaVersion=1,dataVersion=7}
            assert(policy:EnsureSchema(missing).ok)
            assert(not policy:EnsureSchema(missing).changed)
        ''')

    def test_special_member_validation_and_migration_reject_sparse_shape_without_clearing_records(self):
        self.h.load_class('SpecialFormationRulesLogic')
        self.h.load_class('CoreSchemaLogic', {'IsDenseArray', 'IsFiniteInteger'})
        self.lua.execute('''
            _SquadRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetInteger=function(self,key) return key=='LEAGUE_MEMBER_REQUIRED' and 3 or 4 end}
            local policy=_SpecialFormationRulesLogic
            local sparse={'C1','C2','C3','C4'}
            sparse[2]=nil;sparse[6]='C5'
            assert(#sparse==4)
            local shape=policy:ValidateMemberIds('RAID',sparse)
            assert(not shape.ok and shape.code=='FORMATION_MEMBER_COUNT', 'sparse special formation accepted')
            local data={specialFormations={schemaVersion=2,RAID={schemaVersion=2,version=9,
                formationKind='RAID',memberIds=sparse,ownedUnknown=41}}}
            local before=_HttpService:JSONEncode(data)
            local failed=policy:EnsureSchema(data)
            assert(not failed.ok and failed.code=='SQUAD_SPECIAL_STATE_INVALID')
            assert(_HttpService:JSONEncode(data)==before and data.specialFormations.RAID.version==9
                and data.specialFormations.RAID.memberIds[6]=='C5')
            for _,alias in ipairs({'raidMemberIds','championsMemberIds'}) do
                local legacy={[alias]=sparse,ownedUnknown=55}
                local raw=_HttpService:JSONEncode(legacy)
                assert(policy:EnsureSchema(legacy).code=='SQUAD_SPECIAL_STATE_INVALID')
                assert(_HttpService:JSONEncode(legacy)==raw)
            end
            assert(policy:ValidateMemberIds('LEAGUE',{'C1','C2','C3'}).ok)
            assert(policy:ValidateMemberIds('RAID',{'C1','C2','C3','C4'}).ok)
            assert(policy:ValidateMemberIds('RAID',{'C1','C2','C3','C3'}).code=='CHARACTER_DUPLICATED')
            assert(policy:ValidateMemberIds('RAID',{'C1','C2','C3',''}).code=='FORMATION_MEMBER_EMPTY')
        ''')

    def test_failed_squad_post_migration_validation_does_not_publish_draft(self):
        self.h.load_class('SquadDataComponent', {'Hydrate', 'RestorePayload', 'GetData', 'CreateWorkingCopy',
            'MigrateToCurrent', 'SupportMigrateRegularSquads', 'SupportMigrateSpecialFormationSources',
            'InferChampionsSourceSquadId', 'ValidatePayload', 'ValidateData', 'ValidateSpecialFormation',
            'ValidateRegularMemberIds', 'IsPositiveInteger'})
        self.h.load_class('SpecialFormationRulesLogic')
        self.lua.execute('''
            _SquadRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetInteger=function(self,key)
                    if key=='REGULAR_SQUAD_COUNT' then return 1 end
                    return key=='SPECIAL_MEMBER_REQUIRED' and 4 or 3 end,
                NormalizePersistedSquadId=function(self,id) return id end}
            local component=_SquadDataComponent
            local data={schemaVersion=2,dataVersion=7,activeSquadId='squad-01',ownedUnknown=41,
                squads={{squadId='squad-01',version=3,memberIds={'C1','C2','C3'}}},
                dispatchPresets={['PRESET:1']={version=9,lastActionId='retained-action',
                    memberIds={'C1','C2'},ownedUnknown=55}}}
            component:Hydrate(_HttpService:JSONEncode(data))
            local before=component.PayloadJson
            local cachedBefore=_HttpService:JSONEncode(component:GetData())
            local result=component:MigrateToCurrent()
            assert(not result.ok and result.code=='SQUAD_POST_MIGRATION_INVALID')
            assert(component.PayloadJson==before, 'failed migration published normalized or truncated data')
            assert(_HttpService:JSONEncode(component:GetData())==cachedBefore)
            data.dispatchPresets['PRESET:1'].memberIds[3]='C3'
            component:Hydrate(_HttpService:JSONEncode(data))
            local migrated=component:MigrateToCurrent()
            assert(migrated.ok and migrated.changed and component:ValidatePayload())
            local saved=component.PayloadJson
            local loaded=component:GetData()
            assert(loaded.schemaVersion==1 and loaded.dataVersion==8 and loaded.ownedUnknown==41)
            assert(loaded.dispatchPresets['PRESET:1'].version==9
                and loaded.dispatchPresets['PRESET:1'].lastActionId=='retained-action'
                and loaded.dispatchPresets['PRESET:1'].ownedUnknown==55)
            component:Hydrate(saved)
            local repeated=component:MigrateToCurrent()
            assert(repeated.ok and not repeated.changed and component.PayloadJson==saved)
        ''')

    def test_squad_versions_use_exact_positive_wire_integers_without_repairing_unsafe_saved_values(self):
        self.h.load_class('SquadDataComponent', {'IsPositiveInteger', 'Hydrate', 'RestorePayload',
            'CreateWorkingCopy', 'MigrateToCurrent'})
        self.h.load_class('CoreSchemaLogic', {'IsRequestInteger', 'IsFiniteInteger'})
        self.lua.execute('''
            local component=_SquadDataComponent
            for _,valid in ipairs({1,7,9007199254740991}) do assert(component:IsPositiveInteger(valid)) end
            for _,bad in ipairs({math.huge,-math.huge,0/0,0,-1,1.5,'1',9007199254740992}) do
                assert(not component:IsPositiveInteger(bad), 'invalid squad version accepted')
            end
            assert(not component:IsPositiveInteger(nil))
            _SquadRuleCatalogLogic={EnsureLoaded=function() return true end}
            component:Hydrate('{'..'"schemaVersion":1,"dataVersion":9007199254740992,"ownedUnknown":41}')
            local before=component.PayloadJson
            local failed=component:MigrateToCurrent()
            assert(not failed.ok and failed.code=='SQUAD_DATA_VERSION_INVALID')
            assert(component.PayloadJson==before)
        ''')

    def test_regular_squad_rejects_sparse_three_member_input(self):
        """SetSquad must not publish a payload that its own validator rejects."""
        self.h.load_class(
            "SquadDataComponent",
            {"ValidateRegularMemberIds", "SetSquad"},
        )
        self.lua.execute(
            """
            local squads = _SquadDataComponent
            local data = {
                dataVersion = 1,
                activeSquadId = 'squad-1',
                squads = {{squadId = 'squad-1', version = 1}}
            }
            squads.CreateWorkingCopy = function(self) return data end
            squads.RestorePayload = function(self, payloadJson)
                self.restoreCalls = (self.restoreCalls or 0) + 1
                self.lastPayloadJson = payloadJson
            end
            _SquadRuleCatalogLogic = {
                EnsureLoaded = function(self) return true end,
                GetInteger = function(self, key)
                    if key == 'REGULAR_MEMBER_REQUIRED' then return 3 end
                    if key == 'REGULAR_MEMBER_MAX' then return 3 end
                    error('unexpected key ' .. tostring(key))
                end
            }
            local characterData = {
                GetEligibility = function(self, characterId, pendingJobs)
                    return {ok = true, code = 'OK'}
                end
            }
            _reviewSquadResult = squads:SetSquad(
                'squad-1', 'C1', nil, 'C3', 1, 'squad-action-1', characterData, nil)
            _reviewSquadData = data
            _reviewSquadComponent = squads
            """
        )

        result = self.lua.globals()["_reviewSquadResult"]
        data = self.lua.globals()["_reviewSquadData"]
        component = self.lua.globals()["_reviewSquadComponent"]
        self.assertFalse(result["ok"])
        self.assertEqual("SQUAD_MEMBER_COUNT", result["code"])
        self.assertIsNone(data["squads"][1]["memberIds"])
        self.assertIsNone(component["restoreCalls"])

    def test_regular_squad_preserves_duplicate_member_error(self):
        self.h.load_class(
            "SquadDataComponent",
            {"ValidateRegularMemberIds", "SetSquad"},
        )
        self.lua.execute(
            """
            local squads = _SquadDataComponent
            local data = {
                dataVersion = 1,
                activeSquadId = 'squad-1',
                squads = {{squadId = 'squad-1', version = 1}}
            }
            squads.CreateWorkingCopy = function(self) return data end
            _SquadRuleCatalogLogic = {
                EnsureLoaded = function(self) return true end,
                GetInteger = function(self, key)
                    if key == 'REGULAR_MEMBER_REQUIRED' then return 3 end
                    if key == 'REGULAR_MEMBER_MAX' then return 3 end
                    error('unexpected key ' .. tostring(key))
                end
            }
            _reviewDuplicateSquadResult = squads:SetSquad(
                'squad-1', 'C1', 'C1', 'C3', 1, 'squad-action-duplicate', {}, nil)
            """
        )

        result = self.lua.globals()["_reviewDuplicateSquadResult"]
        self.assertFalse(result["ok"])
        self.assertEqual("CHARACTER_DUPLICATED", result["code"])

    def test_invalid_scout_preference_rolls_back_lazy_lifecycle_write(self):
        """Rejected preference input must not leave EnsureLifecycle side effects published."""
        self.h.load_class("ScoutPreferenceApplicationLogic", {"SetScoutPreference"})
        self.lua.execute(
            """
            local app = _ScoutPreferenceApplicationLogic
            local pending = {
                PayloadJson = 'pending-before',
                EnsureLifecycle = function(self)
                    self.PayloadJson = 'pending-normalized'
                    return {schemaVersion = 4, scoutPreference = 'BALANCED'}
                end
            }
            local manager = {LoadComplete = true, BuildClientSnapshotJson = function(self) return '{}' end}
            local owner = {
                GetComponent = function(self, name)
                    if name == 'script.PlayerDBManagerComponent' then return manager end
                    if name == 'script.PendingJobComponent' then return pending end
                    return nil
                end
            }
            isvalid = function(value) return value ~= nil end
            _PersistenceDomainRegistryLogic = {PendingJobsKey = 'PendingJobs'}
            _PersistenceUnitOfWorkLogic = {
                Begin = function(self, actualOwner, participants)
                    return {ok = true, pending = pending, before = pending.PayloadJson}
                end,
                ChangedEntries = function(self, unitOfWork)
                    if unitOfWork.pending.PayloadJson ~= unitOfWork.before then return {unitOfWork.pending} end
                    return {}
                end,
                Rollback = function(self, unitOfWork)
                    _reviewScoutRollbackCount = (_reviewScoutRollbackCount or 0) + 1
                    unitOfWork.pending.PayloadJson = unitOfWork.before
                    return {ok = true}
                end,
                Commit = function(self, unitOfWork, options)
                    _reviewScoutCommitCount = (_reviewScoutCommitCount or 0) + 1
                    return {ok = true, mutated = true}
                end
            }
            _FacilityScoutDomainLogic = {
                SetScoutPreference = function(self, lifecycle, preference)
                    return {ok = false, code = 'SCOUT_PREFERENCE_INVALID', mutated = false}
                end
            }
            _reviewScoutRollbackCount = 0
            _reviewScoutCommitCount = 0
            _reviewScoutResult = app:SetScoutPreference(owner, 'INVALID')
            _reviewScoutPending = pending
            """
        )

        result = self.lua.globals()["_reviewScoutResult"]
        pending = self.lua.globals()["_reviewScoutPending"]
        self.assertFalse(result["ok"])
        self.assertEqual("SCOUT_PREFERENCE_INVALID", result["code"])
        self.assertEqual(1, self.lua.globals()["_reviewScoutRollbackCount"])
        self.assertEqual(0, self.lua.globals()["_reviewScoutCommitCount"])
        self.assertEqual("pending-before", pending["PayloadJson"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
