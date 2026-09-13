"""Execute authored catalog guards; native dataset access is an explicit test double."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class CatalogIntegerBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("MasterDataValueLogic")

    def test_integer_contract_rejects_infinity_without_narrowing_finite_integers(self):
        self.h.lua.execute("""
            local values = _MasterDataValueLogic
            for _, value in ipairs({0, -1, 1, 7.0, math.mininteger, math.maxinteger}) do
                assert(values:IsInteger(value), 'valid finite integer rejected')
            end
            for _, value in ipairs({math.huge, -math.huge, 0/0, 1.5, '1', false, {}}) do
                assert(not values:IsInteger(value), 'non-finite or non-integer value accepted')
            end
            assert(not values:IsInteger(nil))
        """)

    def test_ledger_load_rejects_overflowed_csv_numbers_without_partial_publication(self):
        self.h.load_class("ResourceLedgerCatalogLogic")
        self.h.lua.execute("""
            _DataSetManifestCatalogLogic = {HasDeclaredRows=function() return true end}
            _ValidationResultLogic = {Fail=function() end}
            local row = {enabled='true', itemId='gold', store='GOLD', category='CURRENCY',
                initialAmount='0', makerTestMinimum='0', sortOrder='1',
                effectKind='', effectValue='', maintainerNote='finite integer boundary fixture'}
            local data = {GetRowCount=function() return 1 end,
                GetCell=function(self, index, key) assert(index == 1); return row[key] end}
            _DataService = {GetTable=function(self, name) assert(name == 'ResourceLedgerData'); return data end}
            local ledger = _ResourceLedgerCatalogLogic
            assert(ledger:EnsureLoaded(), 'valid catalog must remain accepted')
            for _, key in ipairs({'initialAmount','makerTestMinimum','sortOrder'}) do
                ledger.IsReady=false; ledger.EntriesById=nil; ledger.OrderedIds=nil; ledger.IdsByStore=nil
                row.initialAmount='0'; row.makerTestMinimum='0'; row.sortOrder='1'
                row[key]='1e309'
                if key == 'initialAmount' then row.makerTestMinimum='1e309' end
                assert(tonumber(row[key]) == math.huge, 'fixture must overflow the numeric parser')
                assert(not ledger:EnsureLoaded(), 'overflowing CSV number published: '..key)
                assert(ledger.LastErrorCode == 'RESOURCE_LEDGER_ROW_INVALID')
                assert(ledger.EntriesById == nil and ledger.OrderedIds == nil and ledger.IdsByStore == nil,
                    'invalid catalog leaked partially loaded data')
            end
        """)

    def test_attachment_guard_matches_payout_integer_boundary(self):
        self.h.load_class("ResourceLedgerCatalogLogic")
        self.h.load_class("ResourceLedgerDomainLogic")
        self.h.lua.execute("""
            local catalog = _ResourceLedgerCatalogLogic
            catalog.IsReady=true; catalog.EntriesById={gold={store='GOLD'}}
            catalog.OrderedIds={'gold'}; catalog.IdsByStore={GOLD={'gold'}}
            for _, shape in ipairs({'items', 'wallet', 'stackables'}) do
                for _, amount in ipairs({0, 1, 9007199254740991}) do
                    local attachment = {[shape]={gold=amount}}
                    assert(catalog:FindInvalidAttachmentEntry(attachment) == '')
                    assert(_ResourceLedgerDomainLogic:Classify(attachment[shape]).ok)
                end
                for _, amount in ipairs({-1, 1.5, math.huge, -math.huge, 0/0, 9007199254740992, '1'}) do
                    local attachment = {[shape]={gold=amount}}
                    assert(not _ResourceLedgerDomainLogic:Classify(attachment[shape]).ok)
                    assert(catalog:FindInvalidAttachmentEntry(attachment) == 'gold#amount',
                        'catalog accepts an amount the payout rejects: '..tostring(amount))
                end
            end
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
