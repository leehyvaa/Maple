"""Run the actual operator audit scan/merge/filter code across native page boundaries.

Only DataStorage pages and JSON transport are host ports; no live account is read.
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


if __name__ == '__main__':
    unittest.main()
