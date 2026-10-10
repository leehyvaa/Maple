"""Run the actual operator audit scan/merge/filter code across native page boundaries.

Storage pages, authorization, authenticated actor and JSON are host ports.
ListAudit, GetAuditDetail and storage reads use production methods; no live account is read.
The stored phase shapes match INTENT/BIND/RESULT producers in OperatorOperationLogic.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorAuditGroupingTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorProfileCodeLogic', 'OperatorInspectionPolicyLogic', 'OperatorAccountFieldCatalogLogic',
                     'OperatorAccountAuditStorageLogic']:
            self.h.load_class(name)
        self.h.lua.execute(r'''
            audit = _OperatorAccountAuditStorageLogic
            nativeReads = 0
            nativeLoads = 0
            failNextLoad = false

            function phase(id, kind, at)
                local record = {kind='DE_OPERATOR_AUDIT', schemaVersion=1,
                    profileCode='review-actor', operationId=id, phase=kind, atUtcMs=at}
                if kind == 'INTENT' then
                    record.action = 'RECLAIM_ASSETS'
                    record.target = {profileCode='review-target'}
                    record.reason = {text='controlled regression', caseId='review-case'}
                elseif kind == 'RESULT' then
                    record.action = 'RECLAIM_ASSETS'
                    record.effectState = 'COMMITTED'
                elseif kind == 'BIND' then
                    record.clientActionId = 'review-action-' .. id
                end
                return record
            end

            function seed(chunks)
                audit.Queries = {}
                nativeReads, nativeLoads = 0, 0
                local encoded = {}
                for i, records in ipairs(chunks) do
                    encoded[i] = {}
                    for _, record in ipairs(records) do
                        table.insert(encoded[i], {Value=_HttpService:JSONEncode(record)})
                    end
                end
                pages = {index=1, IsLastPage=#encoded==1}
                function pages:GetCurrentPageDatas() return encoded[self.index] end
                function pages:LoadNextPageAndWait()
                    nativeLoads = nativeLoads + 1
                    if failNextLoad then failNextLoad = false return 1000005 end
                    return 0
                end
                function pages:MoveToNextPageAndWait()
                    self.index = self.index + 1
                    self.IsLastPage = self.index == #encoded
                    return 0
                end
                _DataStorageService = {GetUserDataStorage=function(_, profile)
                    assert(profile == 'review-actor')
                    return {GetPagesAndWait=function(_, tag)
                        assert(tag == 'opsadm')
                        nativeReads = nativeReads + 1
                        return 0, pages
                    end}
                end}
            end

            function collect(request)
                local all, responses = {}, {}
                local cursor = ''
                for attempt=1,100 do
                    local current = request
                    if cursor ~= '' then current = {cursor=cursor} end
                    local result = audit:List('review-actor', current)
                    assert(result.ok, result.code)
                    table.insert(responses, result)
                    for _, row in ipairs(result.rows) do table.insert(all, row) end
                    if result.enumerationComplete then
                        assert(result.nextCursor == '')
                        return all, responses
                    end
                    assert(result.nextCursor ~= '', 'unfinished scan must have a continuation')
                    cursor = result.nextCursor
                end
                error('audit did not finish within the bounded fixture')
            end

            function expectCommitted(row, id)
                assert(row.operationId == id, 'wrong operation')
                assert(row.action == 'RECLAIM_ASSETS', 'operation action was published before INTENT')
                assert(row.effectState == 'COMMITTED', 'completed operation lost its RESULT state')
                assert(row.targetProfileCode == 'review-target', 'operation target was published before INTENT')
                assert(row.atUtcMs == 1000, 'operation time must use the INTENT, not scan order')
            end
        ''')

    def test_intent_then_result_has_the_committed_state(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'INTENT', 1000), phase('op-1', 'RESULT', 2000)}})
            local rows = collect({groupByOperation=true})
            assert(#rows == 1)
            expectCommitted(rows[1], 'op-1')
        ''')

    def test_result_then_intent_has_the_target_and_intent_time(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'RESULT', 2000), phase('op-1', 'INTENT', 1000)}})
            local rows = collect({groupByOperation=true})
            assert(#rows == 1)
            expectCommitted(rows[1], 'op-1')
        ''')

    def test_binding_before_other_phases_does_not_publish_a_blank_operation(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'BIND', 1001), phase('op-1', 'INTENT', 1000),
                phase('op-1', 'RESULT', 2000)}})
            local rows = collect({groupByOperation=true})
            assert(#rows == 1)
            expectCommitted(rows[1], 'op-1')
        ''')

    def test_phases_on_different_native_pages_are_merged_before_delivery(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'INTENT', 1000)}, {phase('op-1', 'RESULT', 2000)}})
            local rows, responses = collect({groupByOperation=true})
            assert(#rows == 1)
            expectCommitted(rows[1], 'op-1')
            assert(#responses[1].rows == 0 and not responses[1].enumerationComplete,
                'an unfinished grouped row cannot be treated as a confirmed result')
            assert(nativeReads == 1 and nativeLoads == 1)
        ''')

    def test_period_filter_uses_the_merged_intent_time(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'RESULT', 2000)}, {phase('op-1', 'INTENT', 1000)}})
            local rows = collect({groupByOperation=true, fromUtcMs=1500, toUtcMs=2500})
            assert(#rows == 0, 'RESULT timestamp must not admit an operation outside its INTENT period')
        ''')

    def test_all_filters_remain_bound_to_the_original_query(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'RESULT', 2000)}, {phase('op-1', 'INTENT', 1000),
                phase('op-2', 'INTENT', 1000), phase('op-2', 'RESULT', 2000)}})
            local first = audit:List('review-actor', {groupByOperation=true, operationId='op-1',
                action='RECLAIM_ASSETS', status='COMMITTED', targetProfileCode='review-target',
                caseId='review-case', fromUtcMs=900, toUtcMs=1100})
            assert(first.ok and #first.rows == 0 and first.nextCursor ~= '')
            local last = audit:List('review-actor', {cursor=first.nextCursor, operationId='op-2',
                groupByOperation=false, status='DENIED', fromUtcMs=9999})
            assert(last.ok and last.enumerationComplete and #last.rows == 1)
            expectCommitted(last.rows[1], 'op-1')
        ''')

    def test_uncompleted_intent_is_not_hidden_or_invented_as_committed(self):
        self.h.lua.execute(r'''
            seed({{phase('op-pending', 'INTENT', 1000)}})
            local rows = collect({groupByOperation=true})
            assert(#rows == 1 and rows[1].operationId == 'op-pending')
            assert(rows[1].effectState == '' and rows[1].action == 'RECLAIM_ASSETS')
            assert(rows[1].targetProfileCode == 'review-target')
        ''')

    def test_internal_scan_budget_and_result_pages_do_not_drop_or_duplicate_rows(self):
        self.h.lua.execute(r'''
            local records = {}
            for i=1,63 do table.insert(records, phase('op-'..i, 'BIND', 1001)) end
            for i=1,63 do table.insert(records, phase('op-'..i, 'INTENT', 1000)) end
            for i=1,63 do table.insert(records, phase('op-'..i, 'RESULT', 2000)) end
            seed({records})
            local rows, responses = collect({groupByOperation=true})
            assert(#rows == 63, 'each operation must be returned exactly once')
            local seen, delivered = {}, 0
            for i, row in ipairs(rows) do
                assert(not seen[row.operationId])
                seen[row.operationId] = true
                expectCommitted(row, 'op-'..i)
            end
            for _, response in ipairs(responses) do
                assert(#response.rows <= 25, 'a result page must retain the existing 25-row bound')
                delivered = delivered + #response.rows
                if delivered < 63 then assert(not response.enumerationComplete) end
            end
            assert(responses[#responses].totalCount == 63)
            assert(nativeReads == 1 and nativeLoads == 0, 'result paging must not restart native enumeration')
        ''')

    def test_native_page_failure_preserves_the_cursor_and_merged_phases(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'INTENT', 1000)}, {phase('op-1', 'RESULT', 2000)}})
            local first = audit:List('review-actor', {groupByOperation=true})
            assert(first.ok and first.nextCursor ~= '')
            failNextLoad = true
            local failed = audit:List('review-actor', {cursor=first.nextCursor})
            assert(not failed.ok and failed.code == 'AUDIT_UNAVAILABLE' and failed.nativeCode == 1000005)
            assert(audit.Queries['review-actor'].cursor == first.nextCursor)
            local retry = audit:List('review-actor', {cursor=first.nextCursor})
            assert(retry.ok and retry.enumerationComplete)
            local rows = {}
            for _, response in ipairs({first, retry}) do
                for _, row in ipairs(response.rows) do table.insert(rows, row) end
            end
            assert(#rows == 1)
            expectCommitted(rows[1], 'op-1')
            assert(nativeReads == 1 and nativeLoads == 2)
        ''')

    def test_ungrouped_reads_keep_streaming_individual_phases(self):
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'INTENT', 1000)}, {phase('op-1', 'RESULT', 2000)}})
            local rows, responses = collect({groupByOperation=false})
            assert(#rows == 2 and #responses[1].rows == 1)
            assert(rows[1].phase == 'INTENT' and rows[1].atUtcMs == 1000)
            assert(rows[2].phase == 'RESULT' and rows[2].atUtcMs == 2000)
            assert(rows[2].effectState == 'COMMITTED')
        ''')

    def test_empty_or_unrelated_records_do_not_create_operations(self):
        self.h.lua.execute(r'''
            seed({{}})
            local rows, responses = collect({groupByOperation=true})
            assert(#rows == 0 and responses[1].enumerationComplete and responses[1].totalCount == 0)
            seed({{{kind='OTHER', operationId='ignored'}}})
            local unrelated = collect({groupByOperation=true})
            assert(#unrelated == 0)
        ''')



    def install_audit_access_driver(self):
        self.h.load_class('OperatorOperationLogic', {'ListAudit', 'GetAuditDetail', 'ResolveAuditRead'})
        self.h.lua.execute(r'''
            actorProfile = 'review-actor'
            auditCapabilities = {OPERATOR_AUDIT_SELF_READ=true, OPERATOR_AUDIT_ALL_READ=true}
            auditAuthUnavailable = false
            _OperatorActorIdentitySupportLogic = {ResolveActor=function(_, user)
                assert(user == 'reviewer')
                return {ok=true, code='OK', profileCode=actorProfile}
            end}
            _OperatorAuthorizationLogic = {
                HasCapability=function(_, user, capability)
                    assert(user == 'reviewer')
                    return not auditAuthUnavailable and auditCapabilities[capability] == true
                end,
                ResolveCapability=function(_, user, capability)
                    assert(user == 'reviewer' and capability == '')
                    if auditAuthUnavailable then return {ok=false, code='OPERATOR_AUTH_UNAVAILABLE'} end
                    return {ok=true, code='OK', entry={capabilities=auditCapabilities}}
                end
            }
        ''')

    def test_audit_list_drops_rows_after_authority_is_removed_during_initial_read(self):
        self.install_audit_access_driver()
        self.h.lua.execute(r'''
            seed({{phase('op-1', 'INTENT', 1000)}})
            local getStorage = _DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage = function(service, profile)
                local storage = getStorage(service, profile)
                local getPages = storage.GetPagesAndWait
                storage.GetPagesAndWait = function(native, tag)
                    local code, result = getPages(native, tag)
                    auditCapabilities = {}
                    return code, result
                end
                return storage
            end
            local result = _OperatorOperationLogic:ListAudit('reviewer', {})
            assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN')
            assert(result.rows == nil and result.nextCursor == nil and result.knownCount == nil)
            assert(nativeReads == 1)
        ''')

    def test_audit_continuation_drops_rows_after_self_read_is_removed_during_page_load(self):
        self.install_audit_access_driver()
        self.h.lua.execute(r'''
            auditCapabilities = {OPERATOR_AUDIT_SELF_READ=true}
            seed({{phase('op-1', 'INTENT', 1000)}, {phase('op-1', 'RESULT', 2000)}})
            local first = _OperatorOperationLogic:ListAudit('reviewer', {groupByOperation=true})
            assert(first.ok and #first.rows == 0 and first.nextCursor ~= '')
            local loadNext = pages.LoadNextPageAndWait
            pages.LoadNextPageAndWait = function(native)
                local code = loadNext(native)
                auditCapabilities = {}
                return code
            end
            local result = _OperatorOperationLogic:ListAudit('reviewer', {cursor=first.nextCursor})
            assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN' and result.rows == nil)
            assert(nativeLoads == 1)
        ''')

    def test_other_actor_page_requires_all_read_after_downgrade_to_self(self):
        self.install_audit_access_driver()
        self.h.lua.execute(r'''
            actorProfile = 'another-actor'
            seed({{phase('op-1', 'INTENT', 1000)}})
            local getStorage = _DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage = function(service, profile)
                local storage = getStorage(service, profile)
                local getPages = storage.GetPagesAndWait
                storage.GetPagesAndWait = function(native, tag)
                    local code, result = getPages(native, tag)
                    auditCapabilities = {OPERATOR_AUDIT_SELF_READ=true}
                    return code, result
                end
                return storage
            end
            local result = _OperatorOperationLogic:ListAudit('reviewer', {actorProfileCode='review-actor'})
            assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN' and result.rows == nil)
        ''')

    def test_current_self_access_preserves_masked_last_page_and_auth_failure_hides_it(self):
        self.install_audit_access_driver()
        self.h.lua.execute(r'''
            auditCapabilities = {OPERATOR_AUDIT_SELF_READ=true}
            seed({{phase('op-1', 'INTENT', 1000), phase('op-1', 'RESULT', 2000)}})
            local result = _OperatorOperationLogic:ListAudit('reviewer', {groupByOperation=true})
            assert(result.ok and result.enumerationComplete and result.nextCursor == '' and #result.rows == 1)
            expectCommitted(result.rows[1], 'op-1')
            assert(result.rows[1].target == nil and result.rows[1].reason == nil)
            seed({{}})
            local getStorage = _DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage = function(service, profile)
                local storage = getStorage(service, profile)
                local getPages = storage.GetPagesAndWait
                storage.GetPagesAndWait = function(native, tag)
                    local code, result = getPages(native, tag)
                    auditAuthUnavailable = true
                    return code, result
                end
                return storage
            end
            result = _OperatorOperationLogic:ListAudit('reviewer', {})
            assert(not result.ok and result.code == 'OPERATOR_AUTH_UNAVAILABLE' and result.rows == nil)
        ''')


    def install_audit_detail_driver(self):
        self.install_audit_access_driver()
        self.h.lua.execute(r'''
            _SharedStorageLogic = {MissingCode=function() return 1000002 end}
            function seedDetail()
                detailId = 'detail-review-001'
                detailReads = 0
                detailReadHook = nil
                auditAuthUnavailable = false
                auditCapabilities = {OPERATOR_AUDIT_SELF_READ=true}
                detailRecords = {}
                local intent = phase(detailId, 'INTENT', 1000)
                intent.actor = {profileCode='review-actor', userId='reviewer'}
                detailRecords[audit:EventKey(detailId, 'INTENT', '')] = intent
                detailRecords[audit:EventKey(detailId, 'EXECUTION_PREPARED', '1')] =
                    phase(detailId, 'EXECUTION_PREPARED', 1500)
                detailRecords[audit:EventKey(detailId, 'RESULT', 'RECLAIM')] =
                    phase(detailId, 'RESULT', 2000)
                _DataStorageService = {GetUserDataStorage=function(_, profile)
                    assert(profile == 'review-actor', 'detail must use the authenticated actor ledger')
                    return {GetAndWait=function(_, key)
                        detailReads = detailReads + 1
                        local record = detailRecords[key]
                        local raw = record ~= nil and _HttpService:JSONEncode(record) or ''
                        if detailReadHook ~= nil then detailReadHook(key) end
                        return record ~= nil and 0 or 1000002, raw
                    end}
                end}
            end
            function expectDeniedDetail(result, code)
                assert(not result.ok and result.code == code)
                assert(result.intent == nil and result.prepared == nil and result.result == nil)
                assert(result.operationId == nil and result.scope == nil)
            end
        ''')

    def test_audit_detail_drops_every_phase_after_revocation_during_each_native_read(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            for _, phaseName in ipairs({'INTENT', 'EXECUTION_PREPARED', 'RESULT'}) do
                seedDetail()
                local suffix = phaseName == 'EXECUTION_PREPARED' and '1'
                    or (phaseName == 'RESULT' and 'RECLAIM' or '')
                local revokeKey = audit:EventKey(detailId, phaseName, suffix)
                detailReadHook = function(key)
                    if key == revokeKey then auditCapabilities = {} end
                end
                expectDeniedDetail(_OperatorOperationLogic:GetAuditDetail('reviewer', detailId),
                    'OPERATOR_FORBIDDEN')
                assert(detailReads == 3, 'fixture must traverse the production phase reads')
            end
        ''')

    def test_audit_detail_preserves_self_and_all_access_and_existing_metadata(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            for _, capability in ipairs({'OPERATOR_AUDIT_SELF_READ', 'OPERATOR_AUDIT_ALL_READ'}) do
                seedDetail()
                auditCapabilities = {[capability]=true}
                local result = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
                assert(result.ok and result.scope == 'ACTOR_LEDGER' and result.operationId == detailId)
                assert(result.intent.actor.profileCode == 'review-actor')
                assert(result.intent.target.profileCode == 'review-target')
                assert(result.intent.reason.text == 'controlled regression')
                assert(result.prepared.phase == 'EXECUTION_PREPARED')
                assert(result.result.effectState == 'COMMITTED' and detailReads == 3)
            end
            seedDetail()
            auditCapabilities = {OPERATOR_AUDIT_ALL_READ=true}
            detailReadHook = function() auditCapabilities = {OPERATOR_AUDIT_SELF_READ=true} end
            assert(_OperatorOperationLogic:GetAuditDetail('reviewer', detailId).ok,
                'all-to-self downgrade still permits this actor own ledger')
        ''')

    def test_audit_detail_auth_failure_after_last_read_returns_no_metadata(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            seedDetail()
            detailReadHook = function(key)
                if key == audit:EventKey(detailId, 'RESULT', 'RECLAIM') then
                    auditAuthUnavailable = true
                end
            end
            expectDeniedDetail(_OperatorOperationLogic:GetAuditDetail('reviewer', detailId),
                'OPERATOR_AUTH_UNAVAILABLE')
            assert(detailReads == 3)
        ''')

    def test_audit_detail_rejects_without_native_reads_when_authority_is_already_absent(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            seedDetail()
            auditCapabilities = {}
            expectDeniedDetail(_OperatorOperationLogic:GetAuditDetail('reviewer', detailId),
                'OPERATOR_FORBIDDEN')
            assert(detailReads == 0)
        ''')

    def test_audit_detail_storage_failure_never_becomes_missing_or_partial_success(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            for _, phaseName in ipairs({'INTENT', 'EXECUTION_PREPARED', 'RESULT'}) do
                for _, nativeCode in ipairs({1000004, 1000005}) do
                    seedDetail()
                    local suffix = phaseName == 'EXECUTION_PREPARED' and '1'
                        or (phaseName == 'RESULT' and 'RECLAIM' or '')
                    local failedKey = audit:EventKey(detailId, phaseName, suffix)
                    local before = _HttpService:JSONEncode(detailRecords)
                    _DataStorageService.GetUserDataStorage = function(_, profile)
                        assert(profile == 'review-actor')
                        return {GetAndWait=function(_, key)
                            detailReads = detailReads + 1
                            if key == failedKey then return nativeCode, '' end
                            local record = detailRecords[key]
                            return record ~= nil and 0 or 1000002,
                                record ~= nil and _HttpService:JSONEncode(record) or ''
                        end}
                    end
                    local result = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
                    assert(not result.ok and result.code == 'AUDIT_UNAVAILABLE',
                        'failed phase read was certified as missing or complete')
                    assert(result.nativeCode == nativeCode)
                    assert(result.resourceExhausted == (nativeCode == 1000005))
                    assert(result.intent == nil and result.prepared == nil and result.result == nil)
                    assert(_HttpService:JSONEncode(detailRecords) == before,
                        'read-only inspection must preserve the stored phase copies')
                end
            end
        ''')

    def test_audit_detail_corrupt_future_or_misbound_phase_is_not_certified(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            for _, corruption in ipairs({'JSON', 'VERSION', 'OPERATION', 'PROFILE', 'PHASE', 'KIND'}) do
                seedDetail()
                local key = audit:EventKey(detailId, 'RESULT', 'RECLAIM')
                local record = detailRecords[key]
                if corruption == 'VERSION' then record.schemaVersion = 2 end
                if corruption == 'OPERATION' then record.operationId = 'another-operation' end
                if corruption == 'PROFILE' then record.profileCode = 'another-actor' end
                if corruption == 'PHASE' then record.phase = 'INTENT' end
                if corruption == 'KIND' then record.kind = 'OTHER' end
                local before = _HttpService:JSONEncode(detailRecords)
                if corruption == 'JSON' then
                    local getStorage = _DataStorageService.GetUserDataStorage
                    _DataStorageService.GetUserDataStorage = function(service, profile)
                        local storage = getStorage(service, profile)
                        local get = storage.GetAndWait
                        storage.GetAndWait = function(native, readKey)
                            if readKey == key then detailReads = detailReads + 1 return 0, '{invalid' end
                            return get(native, readKey)
                        end
                        return storage
                    end
                end
                local result = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
                assert(not result.ok and result.code == 'AUDIT_UNAVAILABLE',
                    'invalid audit phase was discarded or returned as a confirmed operation')
                assert(result.intent == nil and result.prepared == nil and result.result == nil)
                assert(_HttpService:JSONEncode(detailRecords) == before)
            end
        ''')

    def test_audit_detail_optional_phases_missing_and_legacy_result_suffixes_still_read(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            for _, suffix in ipairs({'RECLAIM', 'RESTORE', 'QUEUE'}) do
                seedDetail()
                local reclaimKey = audit:EventKey(detailId, 'RESULT', 'RECLAIM')
                local result = detailRecords[reclaimKey]
                detailRecords[reclaimKey] = nil
                detailRecords[audit:EventKey(detailId, 'RESULT', suffix)] = result
                detailRecords[audit:EventKey(detailId, 'EXECUTION_PREPARED', '1')] = nil
                local loaded = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
                assert(loaded.ok and loaded.intent.phase == 'INTENT' and loaded.prepared == nil)
                assert(loaded.result.effectState == 'COMMITTED')
            end
            seedDetail()
            detailRecords = {}
            local missing = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
            assert(not missing.ok and missing.code == 'ASSET_NOT_FOUND')
            seedDetail()
            detailRecords[audit:EventKey(detailId, 'RESULT', 'RECLAIM')] = nil
            local pending = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
            assert(pending.ok and pending.intent.phase == 'INTENT' and pending.result == nil)
        ''')

    def test_existing_reset_result_remains_visible_and_failed_read_stays_unconfirmed(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            seedDetail()
            local resetKey = audit:EventKey(detailId, 'RESULT', 'RESET')
            detailRecords[audit:EventKey(detailId, 'RESULT', 'RECLAIM')] = nil
            detailRecords[audit:EventKey(detailId, 'EXECUTION_PREPARED', '1')] = nil
            detailRecords[audit:EventKey(detailId, 'INTENT', '')].action = 'RESET_ACCOUNT'
            -- Persisted schemaVersion 1 shape emitted by OperatorAccountResetLogic.Finish.
            detailRecords[resetKey] = {kind='DE_OPERATOR_AUDIT',schemaVersion=1,
                profileCode='review-actor',operationId=detailId,phase='RESULT',action='RESET_ACCOUNT',
                effectState='COMMITTED',scopes={'CURRENCY'},resetEpoch=3,
                backup={id='retained-backup-id',mode='ACKED'},shared={},
                targetReceiptKey='opsreceipt:v1:'..detailId..':RESET',atUtcMs=2000}
            local before = _HttpService:JSONEncode(detailRecords)
            local result = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
            assert(result.ok and result.result ~= nil and result.result.effectState == 'COMMITTED',
                'existing RESET result disappeared from operation detail')
            assert(result.result.action == 'RESET_ACCOUNT' and result.result.resetEpoch == 3)
            assert(result.result.backup.id == 'retained-backup-id')
            assert(result.result.targetReceiptKey == 'opsreceipt:v1:'..detailId..':RESET')
            local open = _DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage = function(service, profile)
                local storage = open(service, profile)
                local get = storage.GetAndWait
                storage.GetAndWait = function(native, key)
                    if key == resetKey then return 1000004, '' end
                    return get(native, key)
                end
                return storage
            end
            local failed = _OperatorOperationLogic:GetAuditDetail('reviewer', detailId)
            assert(not failed.ok and failed.code == 'AUDIT_UNAVAILABLE' and failed.nativeCode == 1000004)
            assert(failed.intent == nil and failed.result == nil)
            assert(_HttpService:JSONEncode(detailRecords) == before)
        ''')

    def test_compensation_group_uses_delivered_stage_regardless_of_page_or_clock_order(self):
        self.h.lua.execute(r'''
            for _, reverse in ipairs({false,true}) do
                local intent=phase('mail-op', 'INTENT', 1000)
                intent.action='COMPENSATION_MAIL'
                local queued=phase('mail-op', 'RESULT', 3000)
                queued.action='COMPENSATION_MAIL'; queued.effectState='QUEUE_CONFIRMED'
                local delivered=phase('mail-op', 'RESULT', 2000)
                delivered.action='COMPENSATION_MAIL'; delivered.effectState='DELIVERED'
                seed(reverse and {{delivered},{queued,intent}} or {{intent,queued},{delivered}})
                local rows=collect({groupByOperation=true,status='DELIVERED'})
                assert(#rows==1 and rows[1].effectState=='DELIVERED',
                    'completed mail regressed to queued because of enumeration or corrected UTC order')
                assert(rows[1].atUtcMs==1000 and rows[1].targetProfileCode=='review-target')
            end
        ''')

    def test_compensation_detail_reads_actual_delivery_result_and_keeps_missing_delivery_queued(self):
        self.install_audit_detail_driver()
        self.h.lua.execute(r'''
            seedDetail()
            detailRecords[audit:EventKey(detailId,'RESULT','RECLAIM')]=nil
            detailRecords[audit:EventKey(detailId,'EXECUTION_PREPARED','1')]=nil
            detailRecords[audit:EventKey(detailId,'INTENT','')].action='COMPENSATION_MAIL'
            local queued=phase(detailId,'RESULT',3000)
            queued.action='COMPENSATION_MAIL'; queued.effectState='QUEUE_CONFIRMED'; queued.deliveryId='retained-delivery'
            local delivered=phase(detailId,'RESULT',2000)
            delivered.action='COMPENSATION_MAIL'; delivered.effectState='DELIVERED'; delivered.deliveryId='retained-delivery'
            detailRecords[audit:EventKey(detailId,'RESULT','QUEUE')]=queued
            detailRecords[audit:EventKey(detailId,'RESULT','MAIL_DELIVERED')]=delivered
            local before=_HttpService:JSONEncode(detailRecords)
            local result=_OperatorOperationLogic:GetAuditDetail('reviewer',detailId)
            assert(result.ok and result.result.effectState=='DELIVERED',
                'detail hid the stored MAIL_DELIVERED outcome behind QUEUE')
            assert(result.result.deliveryId=='retained-delivery' and result.result.atUtcMs==2000)
            assert(_HttpService:JSONEncode(detailRecords)==before)
            detailRecords[audit:EventKey(detailId,'RESULT','MAIL_DELIVERED')]=nil
            local pending=_OperatorOperationLogic:GetAuditDetail('reviewer',detailId)
            assert(pending.ok and pending.result.effectState=='QUEUE_CONFIRMED')
        ''')

if __name__ == '__main__':
    unittest.main()
