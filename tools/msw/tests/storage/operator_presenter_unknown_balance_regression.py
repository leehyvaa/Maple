"""Actual summary/public-row/text pipeline preserves unknown versus stored zero; no UI runtime."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PresenterUnknownBalanceTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorAccountReadAdapterLogic', {'BuildSummary'})
        self.h.load_class('OperatorPlayerDirectoryLogic', {'PublicRow', 'FieldValue', 'CompareNumber'})
        self.h.load_class('OperatorAccountPresenterLogic')
        self.h.lua.execute('''
            presenter=_OperatorAccountPresenterLogic
            _PresentationCopyCatalogLogic={Text=function(_,key)
                assert(key=='ui.p2.admin2.account_presenter.unavailable');return 'UNAVAILABLE'
            end}
            read={ok=true,profileCode='target',observedAtUtcMs=1000,domains={
                PlayerCore={status='READABLE',data={ownerProfileCode='target',resetEpoch=2}},
                Resources={status='READABLE',data={gold=123,wallet={},extension=false}},
                Characters={status='READABLE',data={characters={}}},
                Inventory={status='READABLE',data={items={},stackables={}}},
                PendingJobs={status='READABLE',data={jobs={},lifecycle={}}}}}
            function row()
                local result=_OperatorAccountReadAdapterLogic:BuildSummary(read)
                assert(result.ok,result.code)
                lastSummary=result.summary
                return _OperatorPlayerDirectoryLogic:PublicRow(result.summary)
            end
        ''')

    def test_absent_wallet_balances_stay_unknown_even_when_gold_is_readable(self):
        self.h.lua.execute('''local before=_HttpService:JSONEncode(read)
            local result=row();assert(result.availability.gold=='READ' and result.gold==123)
            assert(result.dimensionCrystal==nil and result.expeditionToken==nil)
            assert(_OperatorPlayerDirectoryLogic:CompareNumber(
                _OperatorPlayerDirectoryLogic:FieldValue(lastSummary,'resource.dimension_crystal'),'isMissing','',false))
            assert(presenter:AccountCell(result,'dimensionCrystal')=='UNAVAILABLE','missing crystal displayed as zero')
            assert(presenter:AccountCell(result,'expeditionToken')=='UNAVAILABLE','missing token displayed as zero')
            assert(presenter:AccountCell(result,'gold')=='123')
            assert(_HttpService:JSONEncode(read)==before and read.domains.Resources.data.extension==false)
        ''')

    def test_explicit_zero_balances_and_empty_owned_collection_remain_zero(self):
        self.h.lua.execute('''read.domains.Resources.data={gold=0,wallet={dimension_crystal=0,expedition_token=0}}
            local result=row()
            assert(not _OperatorPlayerDirectoryLogic:CompareNumber(
                _OperatorPlayerDirectoryLogic:FieldValue(lastSummary,'resource.dimension_crystal'),'isMissing','',false))
            for _,field in ipairs({'gold','dimensionCrystal','expeditionToken','activeCharacters'})do
                assert(presenter:AccountCell(result,field)=='0',field)
            end
        ''')

    def test_failed_resource_read_stays_unknown_without_changing_numeric_formatting(self):
        self.h.lua.execute('''read.domains.Resources.status='DECODE_FAILED'
            local result=row()
            for _,field in ipairs({'gold','dimensionCrystal','expeditionToken'})do
                assert(presenter:AccountCell(result,field)=='UNAVAILABLE',field)
            end
            assert(presenter:GroupDigits('123456789')=='123,456,789')
            assert(presenter:GroupDigits('-12345')=='-12,345')
        ''')

    def test_missing_field_is_not_inferred_from_a_domain_read_marker(self):
        self.h.lua.execute('''
            assert(presenter:Missing('nil','READ')=='UNAVAILABLE')
            assert(presenter:AccountCell({progressionLegacy=false},'expeditionLevel')=='UNAVAILABLE')
            assert(presenter:Missing('0','READ')=='0')
        ''')


if __name__ == '__main__':
    unittest.main()
