"""Outbox access distinguishes genuine legacy absence from unsupported stored evidence."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DurableOutboxBranchRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('DurableOutboxPortLogic')
        self.h.lua.execute('''
            function outboxOwner(branch)
                local data={schemaVersion=1,dataVersion=7,lastActionId='old',unknown={keep='yes'}}
                data.marketReleaseOutbox=branch
                local owner={PayloadJson=_HttpService:JSONEncode(data),writes=0}
                function owner:CreateWorkingCopy()return _HttpService:JSONDecode(self.PayloadJson)end
                function owner:ReplaceData(nextData)
                    self.writes=self.writes+1;self.PayloadJson=_HttpService:JSONEncode(nextData)
                end
                return owner
            end
        ''')

    def test_unsupported_branch_is_never_initialized_reserved_or_acknowledged_as_current(self):
        self.h.lua.execute('''
            local port=_DurableOutboxPortLogic
            for _,branch in ipairs({false,0,'corrupt',
                {schemaVersion=2,existing={listingId='existing',createdAtUtcMs=1,future='keep'}},
                {schemaVersion=0},{schemaVersion=0.5},{schemaVersion='1'},{schemaVersion=false}}) do
                local owner=outboxOwner(branch)
                local before=owner.PayloadJson
                local reserved=port:SupportReserveRow(owner,'marketReleaseOutbox','new',
                    {listingId='new',createdAtUtcMs=2},'reserve')
                assert(not reserved.ok and not reserved.mutated,'unsupported storage is not an empty outbox')
                local acked=port:SupportAckRow(owner,'marketReleaseOutbox','existing','ack')
                assert(not acked.ok and not acked.mutated)
                assert(owner.PayloadJson==before and owner.writes==0,'outbox failures preserve the exact original bytes')
            end
        ''')

    def test_unsupported_outbox_rows_are_not_exposed_for_delivery_and_raw_storage_is_preserved(self):
        self.h.lua.execute('''
            local owner=outboxOwner({schemaVersion=2,
                existing={listingId='existing',createdAtUtcMs=1,future='keep'}})
            local before=owner.PayloadJson
            local rows=_DurableOutboxPortLogic:SupportListRows(owner,'marketReleaseOutbox','createdAtUtcMs')
            assert(#rows==0,'unsupported branch cannot become a current delivery request')
            assert(owner.PayloadJson==before and owner.writes==0)
        ''')

    def test_missing_current_and_unversioned_legacy_branches_keep_reserve_list_ack_and_cold_retry(self):
        self.h.lua.execute('''
            local port=_DurableOutboxPortLogic
            for _,version in ipairs({'missing','legacy',1}) do
                local branch=nil
                if version~='missing' then
                    branch={earlier={listingId='earlier',createdAtUtcMs=1,unknown='keep'}}
                    if version==1 then branch.schemaVersion=1 end
                end
                local owner=outboxOwner(branch)
                local before=owner.PayloadJson
                local absent=port:SupportAckRow(owner,'marketReleaseOutbox','absent','no-op')
                assert(absent.ok and not absent.mutated and owner.PayloadJson==before and owner.writes==0)
                local row={listingId='new',createdAtUtcMs=2,unknown='row'}
                local reserved=port:SupportReserveRow(owner,'marketReleaseOutbox','new',row,'reserve')
                assert(reserved.ok and reserved.mutated and owner.writes==1)
                local saved=owner:CreateWorkingCopy()
                assert(saved.dataVersion==8 and saved.unknown.keep=='yes' and saved.lastActionId=='reserve')
                if version=='legacy' then assert(saved.marketReleaseOutbox.schemaVersion==nil)
                else assert(saved.marketReleaseOutbox.schemaVersion==1) end
                before=owner.PayloadJson
                local duplicate=port:SupportReserveRow(owner,'marketReleaseOutbox','new',row,'retry')
                assert(duplicate.ok and not duplicate.mutated and owner.PayloadJson==before)
                local rows=port:SupportListRows(owner,'marketReleaseOutbox','createdAtUtcMs')
                assert(rows[#rows].listingId=='new')
                rows[#rows].unknown='detached'
                assert(owner.PayloadJson==before,'listing rows must not expose a mutable owner cache')
                local acked=port:SupportAckRow(owner,'marketReleaseOutbox','new','ack')
                assert(acked.ok and acked.mutated and owner.writes==2)
                local cold=owner:CreateWorkingCopy()
                assert(cold.dataVersion==9 and cold.unknown.keep=='yes' and cold.marketReleaseOutbox.new==nil)
                if version~='missing' then assert(cold.marketReleaseOutbox.earlier.unknown=='keep') end
                before=owner.PayloadJson
                assert(not port:SupportAckRow(owner,'marketReleaseOutbox','new','retry').mutated)
                assert(owner.PayloadJson==before and owner.writes==2)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
