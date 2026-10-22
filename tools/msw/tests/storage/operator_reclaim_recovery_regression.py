"""Actual reclaim, receipt, immutable audit and login recovery across interrupted writes.

Native storage/clock, entity lookup and the final domain+receipt transaction are
explicit in-memory ports. This does not contact an account or run Maker.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorReclaimRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['MasterDataValueLogic', 'OperatorInspectionPolicyLogic',
                     'OperatorAccountFieldCatalogLogic', 'OperatorAccountAuditStorageLogic',
                     'OperatorOperationReceiptStorageLogic', 'OperatorOperationReceiptLogic', 'OperatorOperationStorageLogic',
                     'OperatorOperationLogic', 'OperatorAssetMutationLogic',
                     'PersistenceUnitOfWorkLogic']:
            self.h.load_class(name)
        self.h.load_class('OperatorOperationRecoveryLogic', {'OnAccountLogin'})
        self.h.load_class('OperatorAuthorizationLogic', {'CapabilitiesForEntry'})
        self.h.lua.execute(r'''
            ops = _OperatorOperationLogic
            audit = _OperatorAccountAuditStorageLogic
            receipt = _OperatorOperationReceiptLogic
            jobs = _OperatorOperationStorageLogic
            now = 1000000
            globalStore, userStores = {}, {['actor-profile']={}, ['target-profile']={}}
            saveCalls, resultWrites = 0, 0
            crashAfterCommit, failCompletion, failResult, failResultRead = false, false, false, false
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
            _OperatorRosterStorageLogic = {Resolve=function(_, userId, profileCode)
                assert(userId == 'actor-user' and profileCode == 'actor-profile')
                return {ok=true, entry={roles={SECURITY_ADMIN=true}}}
            end}
            _OperatorAuthorizationLogic = {
                CapabilitiesForEntry=_OperatorAuthorizationLogic.CapabilitiesForEntry,
                HasCapability=function() return true end,
                ResolveCapability=function() return {ok=true, code='OK'} end
            }
            DataStorageKeyInfo = function(key, version, tag) return {Key=key, Tag=tag} end
            _SharedStorageLogic = {
                MissingCode=function() return 1000002 end,
                Get=function(_, name, key) return {ok=true, value=globalStore[key] or ''} end,
                CompareAndSwap=function(_, name, key, expected, value)
                    if (globalStore[key] or '') ~= expected then return {ok=false, conflict=true} end
                    if failCompletion and key == 'op:reclaim-test-1'
                        and _HttpService:JSONDecode(value).state == 'COMPLETED' then
                        return {ok=false, retryable=true}
                    end
                    globalStore[key] = value
                    return {ok=true}
                end
            }
            _DataStorageService = {GetUserDataStorage=function(_, profile)
                return {
                    GetAndWait=function(_, key)
                        if failResultRead and string.find(key, ':RESULT:RECLAIM', 1, true) then return 1000005, nil end
                        local value = userStores[profile][key]
                        if value == nil then return 1000002, nil end
                        return 0, value
                    end,
                    SetByInfoAndWait=function(_, info, value)
                        if string.find(info.Key, ':RESULT:RECLAIM', 1, true) then
                            if failResult then return 1000005 end
                            resultWrites = resultWrites + 1
                        end
                        userStores[profile][info.Key] = value
                        return 0
                    end
                }
            end}
            function component(data)
                return {
                    PayloadJson=_HttpService:JSONEncode(data),
                    GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
                    CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
                    RestorePayload=function(self, raw) self.PayloadJson=raw end
                }
            end
            resources = component({gold=150, wallet={token=2}, dataVersion=1})
            inventory = component({items={sword={templateId='SWORD', upgrade=5, locked=false}}, dataVersion=1})
            -- Native component state: the UoW resilience port tracks request units in save._T.
            save = {_T={}, Closing=false, WriteInProgress=false, OperationInProgress=false}
            -- Reclaim switches are read through the operator feature gate port.
            _OperatorFeatureGateSupportLogic = {IsEnabled=function() return true end}
            manager = {RequestReady=false, LoadComplete=true, LoadSucceeded=true, UnsafeSession=false,
                MarkDomainsDirty=function() end}
            local components = {
                ['script.PlayerCoreDataComponent']=component({resetEpoch=0}),
                ['script.PlayerResourceComponent']=resources,
                ['script.PlayerInventoryComponent']=inventory,
                ['script.PlayerDBManagerComponent']=manager,
                ['script.PlayerSaveCoordinatorComponent']=save
            }
            owner = {PlayerComponent={ProfileCode='target-profile'},
                GetComponent=function(_, name) return components[name] end}
            manager.SaveOperatorReceiptAndWait = function(_, keys, reason, entry)
                assert(reason == 'OPERATOR_RECLAIM')
                saveCalls = saveCalls + 1
                userStores['target-profile'][entry.key] = entry.raw
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    userStores['target-profile'][key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                -- The target transaction committed, but control never returned to the application.
                if crashAfterCommit then error('INTERRUPTED_AFTER_TARGET_COMMIT') end
                return true
            end
            function seed(equipment)
                globalStore, userStores = {}, {['actor-profile']={}, ['target-profile']={}}
                saveCalls, resultWrites = 0, 0
                ops.PendingAudit = {}
                local assets = equipment and {{kind='EQUIPMENT', id='sword', quantity='1'}}
                    or {{kind='GOLD', id='gold', quantity='10'}}
                local before = _OperatorAssetMutationLogic:Evaluate({gold=100},
                    {items={sword={templateId='SWORD', upgrade=1, locked=false}}}, nil, nil, assets, true)
                assert(before.ok, before.code)
                local job = {kind='DE_OPERATOR_OPERATION', schemaVersion=1, id='reclaim-test-1',
                    action='RECLAIM_ASSETS', state='READY', actorUserId='actor-user',
                    actorProfileCode='actor-profile', targetProfileCode='target-profile',
                    auditState='INTENT_COMMITTED', revision=1,
                    plan={resetEpoch=0, assets=assets, changes=before.changes}}
                globalStore['op:' .. job.id] = _HttpService:JSONEncode(job)
                globalStore['inbox:target-profile'] = _HttpService:JSONEncode({kind='DE_OPERATOR_INBOX',
                    schemaVersion=1, profileCode='target-profile', operationIds={job.id}})
                local intent = {phase='INTENT', operationId=job.id, action=job.action,
                    target={profileCode=job.targetProfileCode}, changes=before.changes, atUtcMs=now}
                assert(audit:Append('actor-profile', audit:EventKey(job.id, 'INTENT', ''), intent).ok)
            end
            function apply()
                local loaded = jobs:Read('op:reclaim-test-1')
                return ops:ApplyReserved(owner, loaded.data, loaded.raw)
            end
            function resultRaw()
                return userStores['actor-profile'][audit:EventKey('reclaim-test-1', 'RESULT', 'RECLAIM')]
            end
            function recover()
                ops.PendingAudit = {}
                _OperatorOperationRecoveryLogic:OnAccountLogin(owner)
                assert(not save.OperationInProgress)
            end
            function interrupted(equipment)
                seed(equipment)
                crashAfterCommit = true
                local ok, err = pcall(apply)
                assert(not ok and string.find(tostring(err), 'INTERRUPTED_AFTER_TARGET_COMMIT', 1, true))
                crashAfterCommit = false
                assert(jobs:Read('op:reclaim-test-1').data.state == 'EXECUTION_RESERVED')
                assert(resultRaw() == nil and saveCalls == 1)
                now = now + 5000
            end
            function assertFinished()
                local job = jobs:Read('op:reclaim-test-1').data
                assert(job.state == 'COMPLETED' and job.auditState == 'RESULT_COMMITTED', job.state .. '/' .. job.auditState)
                local inbox = jobs:Read('inbox:target-profile').data
                assert(inbox.operationIds == nil or #inbox.operationIds == 0)
                assert(saveCalls == 1, 'recovery must not repeat the target effect')
                return job
            end
        ''')

    def test_normal_reclaim_keeps_the_actual_balance_and_one_effect(self):
        self.h.lua.execute(r'''
            seed(false)
            assert(apply().ok)
            assertFinished()
            local result = _HttpService:JSONDecode(resultRaw())
            assert(result.changes[1].before == '150' and result.changes[1].after == '140')
            assert(resources:GetData().gold == 140 and resultWrites == 1)
        ''')

    def test_native_empty_success_is_missing_but_failed_empty_reads_are_not(self):
        self.h.lua.execute(r'''
            local nativeCode, nativeValue = 0, ''
            _DataStorageService.GetUserDataStorage = function()
                return {GetAndWait=function() return nativeCode, nativeValue end}
            end
            local key = receipt:Key('blank-read', 'RECLAIM')
            for _, code in ipairs({0, 1000002, 1000004, 1000005, 1000006}) do
                nativeCode = code
                local read = receipt:Read('target-profile', key)
                local auditRead = audit:ReadKey('actor-profile', 'ops-test')
                if code == 0 then
                    -- f1142b5a6: an effect receipt that reads back as an empty success is corrupt and
                    -- uncertain, never "missing" (missing would allow the effect to be applied again).
                    assert(not read.ok and not read.missing and read.uncertain and read.code == 'RECEIPT_CORRUPT', read.code)
                    assert(auditRead.ok and auditRead.missing)
                elseif code == 1000002 then
                    assert(read.ok and read.missing)
                    assert(auditRead.ok and auditRead.missing)
                else
                    assert(not read.ok and not read.missing)
                    assert(not auditRead.ok and not auditRead.missing)
                end
            end
            -- A native success without any value is still a missing receipt.
            nativeCode, nativeValue = 0, nil
            local absent = receipt:Read('target-profile', key)
            assert(absent.ok and absent.missing)
        ''')

    def test_resume_distinguishes_roster_failure_from_permission_denial(self):
        self.h.lua.execute(r'''
            seed(false)
            local reads = 0
            jobs.Read = function() reads = reads + 1; error('unauthorized storage read') end
            for _, code in ipairs({'OPERATOR_AUTH_UNAVAILABLE', 'FORBIDDEN'}) do
                _OperatorAuthorizationLogic.ResolveCapability = function(_, userId, capability)
                    assert(userId == 'actor-user' and capability == 'OPERATOR_READ')
                    return {ok=false, code=code}
                end
                local result = ops:Resume('actor-user', 'reclaim-test-1')
                local expected = code == 'FORBIDDEN' and 'OPERATOR_FORBIDDEN' or 'OPERATOR_AUTH_UNAVAILABLE'
                assert(not result.ok and result.code == expected, result.code)
            end
            assert(reads == 0 and saveCalls == 0)
        ''')

    def test_manual_reconcile_never_reapplies_an_uncertain_effect(self):
        self.h.lua.execute(r'''
            seed(false)
            local loaded = jobs:Read('op:reclaim-test-1')
            loaded.data.state = 'EXECUTION_RESERVED'
            globalStore['op:reclaim-test-1'] = _HttpService:JSONEncode(loaded.data)
            local result = ops:Resume('actor-user', 'reclaim-test-1')
            assert(not result.ok and result.code == 'OPERATION_OUTCOME_UNKNOWN')
            assert(saveCalls == 0 and resources:GetData().gold == 150)
            interrupted(false)
            local recovered = ops:Resume('actor-user', 'reclaim-test-1')
            assert(recovered.ok)
            assertFinished()
            assert(resources:GetData().gold == 140)
        ''')

    def test_login_after_target_commit_uses_actual_balances_not_preview(self):
        self.h.lua.execute(r'''
            interrupted(false)
            recover()
            local job = assertFinished()
            local result = _HttpService:JSONDecode(resultRaw())
            assert(result.changes[1].before == '150' and result.changes[1].after == '140',
                'recovered RESULT contains the preview balance instead of the committed receipt')
            assert(job.plan.changes[1].before == '150')
            assert(resources:GetData().gold == 140)
        ''')

    def test_login_after_target_commit_uses_actual_equipment_snapshot(self):
        self.h.lua.execute(r'''
            interrupted(true)
            recover()
            assertFinished()
            local result = _HttpService:JSONDecode(resultRaw())
            assert(result.changes[1].snapshot.upgrade == 5, 'recovered equipment snapshot reverted to its old preview')
            assert(inventory:GetData().items == nil or inventory:GetData().items.sword == nil)
        ''')

    def test_committed_audit_survives_lost_job_update_and_later_login(self):
        self.h.lua.execute(r'''
            seed(false)
            failCompletion = true
            assert(apply().ok)
            local original = resultRaw()
            assert(original ~= nil and jobs:Read('op:reclaim-test-1').data.state == 'EXECUTION_RESERVED')
            failCompletion = false
            now = now + 5000
            recover()
            assertFinished()
            assert(resultRaw() == original and resultWrites == 1, 'an immutable RESULT must not be rewritten')
        ''')

    def test_failed_audit_retries_without_reclaiming_assets_again(self):
        self.h.lua.execute(r'''
            seed(false)
            failResult = true
            local first = apply()
            assert(not first.ok and first.code == 'AUDIT_RESULT_PENDING')
            assert(resultRaw() == nil and resources:GetData().gold == 140)
            failResult = false
            now = now + 5000
            recover()
            assertFinished()
            assert(_HttpService:JSONDecode(resultRaw()).changes[1].before == '150')
        ''')

    def test_background_audit_retry_then_login_does_not_conflict_on_time(self):
        self.h.lua.execute(r'''
            seed(false)
            failResult = true
            assert(apply().code == 'AUDIT_RESULT_PENDING')
            failResult = false
            now = now + 40000
            ops:OnUpdate(31)
            local original = resultRaw()
            assert(original ~= nil)
            now = now + 5000
            recover()
            assertFinished()
            assert(resultRaw() == original and resultWrites == 1)
        ''')

    def test_corrupt_or_misbound_receipt_never_finishes_or_publishes_audit(self):
        for field, value in [('raw', '{'), ('kind', 'OTHER'), ('schemaVersion', 2),
                             ('operationId', 'another-operation'), ('effectKind', 'RESTORE'),
                             ('ownerProfileCode', 'other-profile'), ('actorProfileCode', 'other-actor'),
                             ('changes', 'not-a-table')]:
            with self.subTest(field=field):
                # Each case starts from the same real producer shape, not a replacement audit implementation.
                self.h.lua.globals().badField = field
                self.h.lua.globals().badValue = value
                self.h.lua.execute(r'''
                    seed(false)
                    local loaded = jobs:Read('op:reclaim-test-1')
                    local built = receipt:Build('target-profile', loaded.data.id, 'RECLAIM',
                        {actorProfileCode='actor-profile', changes=loaded.data.plan.changes})
                    assert(built.ok)
                    local data = _HttpService:JSONDecode(built.raw)
                    data[badField] = badValue
                    local raw = badField == 'raw' and badValue or _HttpService:JSONEncode(data)
                    local before = globalStore['op:reclaim-test-1']
                    local response = ops:CopyResult(loaded.data, loaded.raw, raw)
                    assert(not response.ok and response.code == 'RECEIPT_INVALID', 'unverified receipt published a committed RESULT')
                    assert(resultRaw() == nil and globalStore['op:reclaim-test-1'] == before)
                    assert(saveCalls == 0 and resultWrites == 0)
                ''')

    def test_existing_audit_read_failure_never_overwrites_or_reapplies(self):
        self.h.lua.execute(r'''
            seed(false)
            failCompletion = true
            assert(apply().ok)
            local original = resultRaw()
            failCompletion = false
            failResultRead = true
            now = now + 5000
            recover()
            assert(resultRaw() == original and saveCalls == 1 and resultWrites == 1)
            assert(jobs:Read('op:reclaim-test-1').data.state ~= 'COMPLETED')
            failResultRead = false
            now = now + 5000
            recover()
            assertFinished()
        ''')

    def test_conflicting_existing_result_stays_pending_without_overwrite(self):
        self.h.lua.execute(r'''
            seed(false)
            failCompletion = true
            assert(apply().ok)
            local data = _HttpService:JSONDecode(resultRaw())
            data.changes[1].before = '999'
            local original = _HttpService:JSONEncode(data)
            userStores['actor-profile'][audit:EventKey('reclaim-test-1', 'RESULT', 'RECLAIM')] = original
            failCompletion = false
            now = now + 5000
            recover()
            assert(jobs:Read('op:reclaim-test-1').data.state == 'EFFECT_COMMITTED_AUDIT_PENDING')
            assert(resultRaw() == original and saveCalls == 1 and resultWrites == 1)
        ''')

    def test_delayed_pending_writer_accepts_the_already_committed_result(self):
        self.h.lua.execute(r'''
            seed(false)
            failCompletion = true
            assert(apply().ok)
            local original = resultRaw()
            failCompletion = false
            failResultRead = true
            now = now + 5000
            recover()
            assert(#ops.PendingAudit == 1)
            failResultRead = false
            now = now + 40000
            ops:OnUpdate(31)
            assert(#ops.PendingAudit == 0, 'pending writer keeps retrying a result that already committed')
            assert(resultRaw() == original and resultWrites == 1 and saveCalls == 1)
        ''')


if __name__ == '__main__':
    unittest.main()
