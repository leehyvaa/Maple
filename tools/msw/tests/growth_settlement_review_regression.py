"""Focused server-path regressions found during the growth/settlement review.

Executes authored mLua method bodies through the local Lua harness. This is not
Maker compilation or runtime verification.
"""
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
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
