"""Operator player directory, paging, and reclaim checks. Native storage is not contacted."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorPlayerManagementTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorAccountFieldCatalogLogic', 'OperatorAssetMutationLogic',
                     'OperatorAccountReadAdapterLogic', 'OperatorPlayerDirectoryLogic']:
            self.h.load_class(name)
        self.h.lua.execute('''
            catalog = _OperatorAccountFieldCatalogLogic
            mutation = _OperatorAssetMutationLogic
            adapter = _OperatorAccountReadAdapterLogic
            directory = _OperatorPlayerDirectoryLogic
            _OperationalFlagLogic = { IsFeatureEnabled = function() return false end }
        ''')

    def test_missing_wallet_is_not_zero_and_shortfall_rejects_all(self):
        self.h.lua.execute('''
            local missing = mutation:Evaluate({ gold = 10, wallet = {} }, { stackables = {} }, nil, nil,
                { { kind = "WALLET", id = "dimension_crystal", quantity = "5" } }, false)
            assert(missing.ok == false and missing.code == "ASSET_NOT_FOUND")
            local short = mutation:Evaluate({ gold = 10, wallet = { dimension_crystal = 4 } }, { stackables = {} }, nil, nil,
                { { kind = "GOLD", id = "gold", quantity = "11" } }, false)
            assert(short.code == "INSUFFICIENT_ASSET")
            local ok = mutation:Evaluate({ gold = 10, wallet = { dimension_crystal = 4 } }, { stackables = {} }, nil, nil,
                { { kind = "GOLD", id = "gold", quantity = "4" }, { kind = "WALLET", id = "dimension_crystal", quantity = "1" } }, false)
            assert(ok.ok and ok.changes[1].after == "6" and ok.changes[2].after == "3")
            local bad = mutation:Evaluate({ gold = 10, wallet = {} }, { stackables = {} }, nil, nil,
                { { kind = "GOLD", id = "gold", quantity = "0" } }, false)
            assert(bad.code == "ARGUMENT_INVALID")
        ''')

    def test_collection_page_passes_the_old_sample_cap(self):
        self.h.lua.execute('''
            local collection = {}
            for index = 1, 30 do collection[string.format("id%02d", index)] = { level = index } end
            local first = adapter:PageCollection(collection, "", 25)
            assert(first.ok and first.totalKnownCount == 30 and first.returnedCount == 25 and first.enumerationComplete == false)
            local second = adapter:PageCollection(collection, first.nextCursor, 25)
            assert(second.returnedCount == 5 and second.enumerationComplete == true and second.rows[5].id == "id30")
        ''')

    def test_unknown_level_is_excluded_from_numeric_filter(self):
        self.h.lua.execute('''
            local summary = { profileCode = "A", expeditionName = "새벽", progression = { level = nil, legacy = true },
                resources = { gold = nil, wallet = {}, energyStored = nil }, facilities = {}, counts = {} }
            local request = { filters = { { field = "expeditionLevel", ["operator"] = "gte", value = "10" } } }
            assert(directory:Matches(summary, request) == false)
            summary.progression.level = 12
            assert(directory:Matches(summary, request) == true)
            local named = { searchField = "expeditionName", searchOperator = "contains", searchValue = "새벽", filters = {} }
            assert(directory:Matches(summary, named) == true)
            named.searchValue = "다른"
            assert(directory:Matches(summary, named) == false)
        ''')

    def test_reclaim_unlocks_unequips_and_ends_the_expedition_without_reward(self):
        self.h.lua.execute('''
            _MasterDataValueLogic.CopyJsonSafe = function(_, value) return value end
            local inventory = { items = { sword = { locked = true, templateId = "SWORD" } },
                equippedByCharacter = { hero = { weapon = "sword", armor = "", accessory = "" } } }
            local evaluated = mutation:Evaluate({ gold = 1, wallet = {} }, inventory, nil, nil,
                { { kind = "EQUIPMENT", id = "sword", quantity = "1" } }, true)
            assert(evaluated.ok and evaluated.changes[1].wasLocked and evaluated.changes[1].equippedOwner == "hero")
            assert(evaluated.changes[1].snapshot.templateId == "SWORD" and evaluated.changes[1].snapshot.locked == true)
            evaluated.changes[1].snapshot.locked = false
            assert(inventory.items.sword.locked == true)
            local characters = { characters = { { characterId = "hero", runLockId = "run-9" } }, dataVersion = 1 }
            local activeRun = { state = "ACTIVE_WAITING_INPUT", dataVersion = 1,
                run = { runId = "run-9", state = "ACTIVE_WAITING_INPUT", memberIds = { "hero" } } }
            local pending = { jobs = { ["AUTO:squad"] = { jobType = "AUTO_EXPLORATION", snapshot = { memberIds = { "hero" } } } }, dataVersion = 1 }
            local release = mutation:ReleaseForReclaim(inventory, characters, activeRun, pending, evaluated.changes)
            assert(release.endedRunId == "run-9" and activeRun.state == "NONE" and activeRun.run.state == "NONE")
            assert(characters.characters[1].runLockId == "")
            assert(pending.jobs["AUTO:squad"] == nil)
            local applied = mutation:Apply({ gold = 1, wallet = {} }, inventory, nil, nil, evaluated, true)
            assert(applied.ok and inventory.items.sword == nil and inventory.equippedByCharacter.hero.weapon == "")
        ''')

    def test_audit_period_and_target_filters_do_not_invent_matches(self):
        self.h.load_class('OperatorAccountAuditStorageLogic')
        self.h.lua.execute('''
            local audit = _OperatorAccountAuditStorageLogic
            local record = { operationId = "op-1", action = "RECLAIM_ASSETS", phase = "RESULT", effectState = "COMMITTED",
                atUtcMs = 5000, target = { profileCode = "TARGET" }, reason = { caseId = "CASE" } }
            assert(audit:MatchesRecord(record, { fromUtcMs = 1000, toUtcMs = 9000, targetProfileCode = "TARGET" }))
            assert(audit:MatchesRecord(record, { fromUtcMs = 6000 }) == false)
            assert(audit:MatchesRecord(record, { targetProfileCode = "OTHER" }) == false)
            assert(audit:MatchesRecord(record, { caseId = "CASE", action = "RECLAIM_ASSETS" }))
        ''')

    def test_between_filter_accepts_a_range_before_number_conversion(self):
        self.h.lua.execute('''
            assert(directory:CompareNumber(150, "between", "100:200", false) == true)
            assert(directory:CompareNumber(50, "between", "100:200", false) == false)
            assert(directory:CompareNumber(nil, "between", "1:2", false) == false)
            local rows = {
                { profileCode = "B", progression = { level = nil } },
                { profileCode = "A", progression = { level = 2 } },
                { profileCode = "C", progression = { level = 9 } } }
            directory:SortMatches(rows, "expeditionLevel", "asc")
            assert(rows[1].profileCode == "A" and rows[2].profileCode == "C" and rows[3].profileCode == "B")
        ''')

    def test_reclaim_forecast_does_not_mutate_until_release(self):
        self.h.lua.execute('''
            _MasterDataValueLogic.CopyJsonSafe = function(_, value) return value end
            local inventory = { items = { sword = { locked = true, templateId = "SWORD" } },
                equippedByCharacter = { hero = { weapon = "sword", armor = "", accessory = "" } } }
            local evaluated = mutation:Evaluate({ gold = 1, wallet = {} }, inventory, nil, nil,
                { { kind = "EQUIPMENT", id = "sword", quantity = "1" } }, true)
            local characters = { characters = { { characterId = "hero", runLockId = "run-9" } }, dataVersion = 1 }
            local activeRun = { state = "ACTIVE", dataVersion = 1, run = { runId = "run-9", state = "ACTIVE", memberIds = { "hero" } } }
            local pending = { jobs = { ["AUTO:squad"] = { jobType = "AUTO_EXPLORATION", snapshot = { memberIds = { "hero" } } } }, dataVersion = 1 }
            local impact = mutation:BuildReclaimImpact(inventory, characters, activeRun, pending, evaluated.changes)
            assert(impact.wouldUnlock and impact.wouldUnequip and impact.endedRunId == "run-9" and #impact.endedJobs == 1)
            assert(activeRun.state == "ACTIVE" and pending.jobs["AUTO:squad"] ~= nil and characters.characters[1].runLockId == "run-9")
            local plain = mutation:BuildReclaimImpact(inventory, nil, nil, nil, {
                { kind = "GOLD", id = "gold", quantity = 1, wasLocked = false, equippedOwner = "" } })
            assert(plain.endedRunId == "" and plain.wouldUnequip == false)
        ''')

    def test_personal_mail_command_does_not_use_the_live_template_path_when_disabled(self):
        self.h.load_class('OperatorCompensationMailLogic')
        self.h.lua.execute('''
            queued = false
            _PersonalMailDeliveryLogic = { Queue = function() queued = true return { ok = true, code = "OK" } end }
            _OperatorAccountFieldCatalogLogic.FeatureOn = function(_, flag) return false end
            local result = _OperatorCompensationMailLogic:QueueFromCommand("operator", { "mailuser", "user", "TEMPLATE", "delivery-id" })
            assert(result.ok == false and result.code == "FEATURE_DISABLED" and queued == false)
        ''')


class OperatorAssetRestoreTests(unittest.TestCase):
    """Real restore/audit/receipt/UoW bodies; native IO and account scheduling are ports."""

    def setUp(self):
        self.h = create_harness()
        for name in ['MasterDataValueLogic', 'OperatorInspectionPolicyLogic',
                     'OperatorAccountFieldCatalogLogic', 'OperatorAccountAuditStorageLogic',
                     'OperatorOperationReceiptLogic', 'OperatorOperationLogic',
                     'PersistenceUnitOfWorkLogic', 'OperatorAssetMutationLogic']:
            self.h.load_class(name)
        self.h.load_class('PlayerInventoryComponent', {'EquipmentItemCount'})
        self.h.lua.execute(r'''
            -- Copy/localization is isolated; this suite verifies restore, audit and durable receipts.
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            ops = _OperatorOperationLogic
            audit = _OperatorAccountAuditStorageLogic
            receipt = _OperatorOperationReceiptLogic
            now = 1000000
            stores = { ['actor-profile'] = {}, ['target-profile'] = {} }
            failedReads = {}
            failResultWrite = false
            failSave = false
            loseSaveAck = false
            durableDomains = {}
            busy = false
            saveCalls = 0
            _UtcSchedulePolicyLogic = { NowUtcMs = function() return now end }
            _OperatorAuthorizationLogic = { HasCapability = function() return true end,
                ResolveCapability = function() return {ok=true,entry={capabilities={ALL=true}}} end,
                CapabilitiesForEntry = function(_,entry) return entry.capabilities end }
            _SharedStorageLogic = { MissingCode = function() return 1000002 end }
            DataStorageKeyInfo = function(key, version, tag) return { Key = key, Tag = tag } end
            _DataStorageService = { GetUserDataStorage = function(_, profile)
                return {
                    GetAndWait = function(_, key)
                        if failedReads[key] then return 1000005, nil end
                        local value = stores[profile][key]
                        if value == nil then return 1000002, nil end
                        return 0, value
                    end,
                    SetByInfoAndWait = function(_, info, raw)
                        if failResultWrite and string.find(info.Key, ':RESULT:RESTORE', 1, true) then return 1 end
                        stores[profile][info.Key] = raw
                        return 0
                    end
                }
            end }
            function component(data)
                return {
                    PayloadJson = _HttpService:JSONEncode(data),
                    CreateWorkingCopy = function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
                    RestorePayload = function(self, raw) self.PayloadJson = raw end
                }
            end
            resources = component({ gold = 10, wallet = { token = 2 }, dataVersion = 1 })
            inventory = component({ items = {}, stackables = { ore = 3 }, capacity = 60, dataVersion = 1 })
            inventory.EquipmentItemCount = _PlayerInventoryComponent.EquipmentItemCount
            manager = {
                LoadComplete = true, LoadSucceeded = true, UnsafeSession = false,
                MarkDomainsDirty = function() end,
                SaveOperatorReceiptAndWait = function(_, keys, reason, entry)
                    saveCalls = saveCalls + 1
                    if failSave then return false end
                    stores['target-profile'][entry.key] = entry.raw
                    durableDomains.Resources = resources.PayloadJson
                    durableDomains.Inventory = inventory.PayloadJson
                    if loseSaveAck then manager.UnsafeSession = true return false end
                    return true
                end
            }
            save = {
                WriteInProgress = false,
                RunAccountOperation = function(_, reason, waitForTurn, invoke)
                    if busy then return { ok = false, code = 'ACCOUNT_BUSY' } end
                    if manager.UnsafeSession then return { ok = false, code = 'PROFILE_NOT_LOADED' } end
                    return invoke()
                end
            }
            local components = {
                ['script.PlayerResourceComponent'] = resources,
                ['script.PlayerInventoryComponent'] = inventory,
                ['script.PlayerDBManagerComponent'] = manager,
                ['script.PlayerSaveCoordinatorComponent'] = save
            }
            target = { PlayerComponent = { ProfileCode = 'target-profile' },
                GetComponent = function(_, name) return components[name] end }
            actor = { PlayerComponent = { ProfileCode = 'actor-profile' }, GetComponent = function() return nil end }
            _UserService = {
                UserEntities = { Values = { target, actor } },
                GetUserEntityByUserId = function(_, userId) if userId == 'actor-user' then return actor end end
            }
            function seedReclaim(before, committed)
                local intent = { phase = 'INTENT', operationId = 'reclaim-source-1', action = 'RECLAIM_ASSETS',
                    actor = { profileCode = 'actor-profile', userId = 'actor-user' },
                    target = { profileCode = 'target-profile' }, changes = before,
                    reason = { text = 'controlled regression' }, atUtcMs = now, resetEpoch = 0 }
                assert(audit:Append('actor-profile', audit:EventKey('reclaim-source-1', 'INTENT', ''), intent).ok)
                local entry = receipt:Build('target-profile', 'reclaim-source-1', 'RECLAIM',
                    { changes = committed or before, actorProfileCode = 'actor-profile', resetEpoch = 0 })
                assert(entry.ok)
                stores['target-profile'][entry.key] = entry.raw
            end
            function restore()
                return ops:Restore('actor-user', 'reclaim-source-1', 'controlled restoration')
            end
            function gold() return resources:CreateWorkingCopy().gold end
            function restoreBinding()
                local key = audit:EventKey('', 'BIND', 'restore-reclaim-source-1')
                return _HttpService:JSONDecode(stores['actor-profile'][key]).operationId
            end
        ''')

    def test_restore_retries_failed_save_with_the_same_operation(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local original = resources.PayloadJson
            failSave = true
            local first = restore()
            assert(not first.ok and first.code == 'SAVE_FAILED', first.code)
            local operationId = restoreBinding()
            assert(resources.PayloadJson == original and gold() == 10)
            assert(stores['target-profile'][receipt:Key(operationId, 'RESTORE')] == nil)
            failSave = false
            now = now + 5000
            local retried = restore()
            assert(retried.ok and retried.code == 'COMPLETED', retried.code)
            assert(retried.operationId == operationId and restoreBinding() == operationId)
            assert(gold() == 15 and saveCalls == 2)
            local duplicate = restore()
            assert(duplicate.ok and duplicate.effectState == 'COMMITTED', duplicate.code)
            assert(gold() == 15 and saveCalls == 2)
        ''')

    def test_restore_retries_account_busy_without_creating_another_effect(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            busy = true
            local first = restore()
            assert(not first.ok and first.code == 'ACCOUNT_BUSY', first.code)
            local bindKey = audit:EventKey('', 'BIND', 'restore-reclaim-source-1')
            assert(stores['actor-profile'][bindKey] == nil)
            assert(gold() == 10 and saveCalls == 0)
            busy = false
            local second = restore()
            assert(second.ok and second.effectState == 'COMMITTED', second.code)
            assert(second.operationId == restoreBinding() and gold() == 15 and saveCalls == 1)
        ''')

    def test_restore_uses_the_committed_equipment_not_the_old_preview(self):
        self.h.lua.execute(r'''
            local oldInventory = { items = { sword = { templateId = 'SWORD', locked = true, upgrade = 1 } } }
            local newInventory = { items = { sword = { templateId = 'SWORD', locked = true, upgrade = 5 } } }
            local assets = { { kind = 'EQUIPMENT', id = 'sword', quantity = '1' } }
            local before = _OperatorAssetMutationLogic:Evaluate({}, oldInventory, nil, nil, assets, true)
            local committed = _OperatorAssetMutationLogic:Evaluate({}, newInventory, nil, nil, assets, true)
            assert(before.ok and committed.ok)
            seedReclaim(before.changes, committed.changes)
            local preview = ops:PreviewRestore('actor-user', {
                sourceOperationId = 'reclaim-source-1', reason = 'controlled restoration' })
            assert(preview.ok and preview.changes[1].snapshot.upgrade == 5,
                'restore preview must use the committed reclaim snapshot')
            local result = ops:CommitRestore('actor-user', { previewId = preview.previewId, clientActionId = 'restore-client-1' })
            assert(result.ok and result.code == 'COMPLETED', result.code)
            local sword = inventory:CreateWorkingCopy().items.sword
            assert(sword.upgrade == 5 and sword.locked == false)
            assert(stores['actor-profile'][audit:EventKey('reclaim-source-1', 'INTENT', '')] ~= nil)
        ''')

    def test_completed_restore_is_readable_offline_and_keeps_the_original_audit(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local first = restore()
            assert(first.ok and first.code == 'COMPLETED', first.code)
            local key = audit:EventKey(first.operationId, 'RESULT', 'RESTORE')
            local original = stores['actor-profile'][key]
            _UserService.UserEntities.Values = { actor }
            now = now + 10000
            local second = restore()
            assert(second.ok and second.code == 'COMPLETED' and second.idempotent, second.code)
            assert(second.operationId == first.operationId and saveCalls == 1 and gold() == 15)
            assert(stores['actor-profile'][key] == original)
        ''')

    def test_result_audit_retries_without_reapplying_the_committed_assets(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            failResultWrite = true
            local first = restore()
            assert(first.ok and first.code == 'AUDIT_RESULT_PENDING' and first.effectState == 'COMMITTED', first.code)
            local key = audit:EventKey(first.operationId, 'RESULT', 'RESTORE')
            assert(stores['actor-profile'][key] == nil and gold() == 15 and saveCalls == 1)
            failResultWrite = false
            now = now + 5000
            local second = restore()
            assert(second.ok and second.code == 'COMPLETED' and second.idempotent, second.code)
            assert(stores['actor-profile'][key] ~= nil and gold() == 15 and saveCalls == 1)
        ''')

    def test_unavailable_effect_receipt_never_replays_an_uncertain_restore(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local first = restore()
            assert(first.ok, first.code)
            local key = receipt:Key(first.operationId, 'RESTORE')
            failedReads[key] = true
            local blocked = restore()
            assert(not blocked.ok and blocked.code == 'OPERATION_OUTCOME_UNKNOWN', blocked.code)
            assert(gold() == 15 and saveCalls == 1)
            failedReads[key] = nil
            assert(restore().code == 'COMPLETED' and gold() == 15 and saveCalls == 1)
        ''')

    def test_receipt_identity_and_schema_must_match_before_preview_or_restore(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local key = receipt:Key('reclaim-source-1', 'RECLAIM')
            local original = stores['target-profile'][key]
            for field, wrong in pairs({ operationId = 'other-operation', effectKind = 'RESTORE',
                ownerProfileCode = 'other-profile', actorProfileCode = 'other-actor', schemaVersion = 2 }) do
                local invalid = _HttpService:JSONDecode(original)
                invalid[field] = wrong
                stores['target-profile'][key] = _HttpService:JSONEncode(invalid)
                local preview = ops:PreviewRestore('actor-user', {
                    sourceOperationId = 'reclaim-source-1', reason = 'controlled restoration' })
                local blocked = restore()
                assert(not preview.ok and not blocked.ok and blocked.code == 'RECEIPT_INVALID', field)
                assert(gold() == 10 and saveCalls == 0)
            end
            stores['target-profile'][key] = '{'
            assert(restore().code == 'RECEIPT_INVALID')
            stores['target-profile'][key] = nil
            assert(restore().code == 'RESTORE_SOURCE_UNCOMMITTED')
            assert(stores['actor-profile'][audit:EventKey('', 'BIND', 'restore-reclaim-source-1')] == nil)
        ''')

    def _check_restore_authority_after_receipt_read(self, disabled_feature):
        self.h.load_class('OperatorOperationReceiptStorageLogic')
        self.h.lua.globals().disabledFeature = disabled_feature
        self.h.lua.execute(r'''
            local allowed, featureAllowed = true, true
            _OperatorAuthorizationLogic.HasCapability = function() return allowed end
            _OperatorAuthorizationLogic.ResolveCapability = function()
                return {ok=allowed,code=allowed and 'OK' or 'FORBIDDEN',entry={capabilities={ALL=true}}}
            end
            _OperatorFeatureGateSupportLogic = { IsEnabled = function() return featureAllowed end }
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local resourceRaw, inventoryRaw = resources.PayloadJson, inventory.PayloadJson
            local getStorage = _DataStorageService.GetUserDataStorage
            local withdrawOnRead, withdrawalCount = true, 0
            _DataStorageService.GetUserDataStorage = function(service, profile)
                local storage = getStorage(service, profile)
                local read = storage.GetAndWait
                storage.GetAndWait = function(self, key)
                    local code, value = read(self, key)
                    if withdrawOnRead and profile == 'target-profile' and string.find(key, ':RESTORE', 1, true) then
                        withdrawalCount = withdrawalCount + 1
                        if disabledFeature then featureAllowed = false else allowed = false end
                    end
                    return code, value
                end
                return storage
            end
            local blocked = restore()
            local expected = disabledFeature and 'FEATURE_DISABLED' or 'OPERATOR_FORBIDDEN'
            assert(not blocked.ok and blocked.code == expected, blocked.code)
            assert(withdrawalCount == 1 and saveCalls == 0 and gold() == 10)
            assert(resources.PayloadJson == resourceRaw and inventory.PayloadJson == inventoryRaw)
            local operationId = restoreBinding()
            assert(stores['target-profile'][receipt:Key(operationId, 'RESTORE')] == nil)
            allowed, featureAllowed, withdrawOnRead = true, true, false
            local retried = restore()
            assert(retried.ok and retried.operationId == operationId, retried.code)
            assert(gold() == 15 and saveCalls == 1)
            assert(restore().idempotent and gold() == 15 and saveCalls == 1)
        ''')

    def test_restore_rejects_role_withdrawn_during_final_receipt_read(self):
        self._check_restore_authority_after_receipt_read(False)

    def test_restore_rejects_feature_disabled_during_final_receipt_read(self):
        self._check_restore_authority_after_receipt_read(True)

    def test_waiting_retry_rechecks_receipt_inside_the_account_operation(self):
        self.h.lua.execute(r'''
            local changes = { { kind = 'GOLD', id = 'gold', quantity = 5 } }
            seedReclaim(changes)
            failSave = true
            assert(restore().code == 'SAVE_FAILED')
            local operationId = restoreBinding()
            failSave = false; saveCalls = 0
            save.RunAccountOperation = function(_, reason, waitForTurn, invoke)
                -- The prior request commits after the outer read but before this queued callback runs.
                local prior = ops:ApplyRestore(target, operationId, 'actor-profile', changes, 'actor-user')
                assert(prior.ok and prior.code == 'COMPLETED', prior.code)
                return invoke()
            end
            local result = restore()
            assert(result.ok and result.idempotent and result.operationId == operationId, result.code)
            assert(gold() == 15 and saveCalls == 1)
        ''')

    def test_multi_domain_failure_rolls_back_then_restores_every_asset_once(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 },
                { kind = 'WALLET', id = 'token', quantity = 3 },
                { kind = 'STACKABLE', id = 'ore', quantity = 7 },
                { kind = 'EQUIPMENT', id = 'sword', quantity = 1,
                    snapshot = { templateId = 'SWORD', locked = true, upgrade = 5 } } })
            local resourceRaw, inventoryRaw = resources.PayloadJson, inventory.PayloadJson
            failSave = true
            assert(restore().code == 'SAVE_FAILED')
            assert(resources.PayloadJson == resourceRaw and inventory.PayloadJson == inventoryRaw)
            failSave = false
            assert(restore().code == 'COMPLETED')
            local r, i = resources:CreateWorkingCopy(), inventory:CreateWorkingCopy()
            assert(r.gold == 15 and r.wallet.token == 5 and i.stackables.ore == 10)
            assert(i.items.sword.upgrade == 5 and not i.items.sword.locked)
            resourceRaw, inventoryRaw = resources.PayloadJson, inventory.PayloadJson
            assert(restore().code == 'COMPLETED' and saveCalls == 2)
            assert(resources.PayloadJson == resourceRaw and inventory.PayloadJson == inventoryRaw)
        ''')

    def test_lost_save_ack_reconciles_durable_receipt_after_reload(self):
        self.h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            loseSaveAck = true
            local first = restore()
            assert(not first.ok and first.code == 'SAVE_FAILED', first.code)
            local operationId = restoreBinding()
            assert(manager.UnsafeSession and gold() == 10)
            assert(stores['target-profile'][receipt:Key(operationId, 'RESTORE')] ~= nil)
            -- Native commit was atomic but its ACK was lost; reconnect reloads the persisted domains.
            resources:RestorePayload(durableDomains.Resources)
            inventory:RestorePayload(durableDomains.Inventory)
            manager.UnsafeSession = false
            loseSaveAck = false
            local retried = restore()
            assert(retried.ok and retried.code == 'COMPLETED' and retried.idempotent, retried.code)
            assert(retried.operationId == operationId and gold() == 15 and saveCalls == 1)
        ''')


if __name__ == '__main__':
    unittest.main()
